local M = {}

local LANE_RANK = {
  yours = 1,
  doing = 2,
  ready = 3,
  held = 4,
  parked = 5,
  past = 6,
}

local PRIO_RANK = {
  H = 1,
  M = 2,
  L = 3,
}

local NOTES_DIR = vim.fn.expand '~/Sites/tasks/notes'

function M.load_cards(include_past)
  local res = vim.system({ 'waybill', 'snapshot' }, { text = true }):wait()
  if res.code ~= 0 then
    return nil, 'waybill snapshot failed: ' .. vim.trim(res.stderr or '')
  end
  local ok, data = pcall(vim.json.decode, res.stdout or '')
  if not ok or type(data) ~= 'table' or type(data.cards) ~= 'table' then
    return nil, 'failed to parse waybill snapshot JSON'
  end

  local cards = vim.tbl_filter(function(c)
    return include_past or c.lane ~= 'past'
  end, data.cards)

  table.sort(cards, function(a, b)
    local la = LANE_RANK[a.lane] or 99
    local lb = LANE_RANK[b.lane] or 99
    if la ~= lb then
      return la < lb
    end
    local pa = PRIO_RANK[a.priority] or 9
    local pb = PRIO_RANK[b.priority] or 9
    if pa ~= pb then
      return pa < pb
    end
    return (a.urgency or 0) > (b.urgency or 0)
  end)

  return cards, nil
end

local function format_card(c)
  local short = (c.uuid or ''):sub(1, 8)
  local proj = (c.project and c.project ~= '') and c.project or '-'
  local badge = c.has_note and ' [note]' or ''
  return string.format('[%-6s] [%-14s] %s  %s%s', c.lane or '?', proj, short, c.title or '', badge)
end

local function card_preview_text(c)
  local lines = {
    '# ' .. (c.title or '(untitled)'),
    '',
    '- id: `' .. (c.uuid or '') .. '`',
    '- lane: `' .. (c.lane or '') .. '`',
    '- project: `' .. (c.project or '') .. '`',
    '- priority: `' .. (c.priority or '') .. '`',
  }
  if c.reference and c.reference ~= '' then
    table.insert(lines, '- ref: `' .. c.reference .. '`')
  end
  if c.visits and #c.visits > 0 then
    table.insert(lines, '')
    table.insert(lines, '## Visits')
    for _, v in ipairs(c.visits) do
      table.insert(lines, '- ' .. (v.text or ''))
    end
  end
  return table.concat(lines, '\n')
end

local function open_card_note(card)
  local note_path = NOTES_DIR .. '/' .. card.uuid .. '.md'
  if vim.fn.filereadable(note_path) == 0 then
    local res = vim.system({ 'waybill', 'note', card.uuid }, { text = true }):wait()
    local printed = vim.trim(res.stdout or '')
    if res.code == 0 and printed ~= '' then
      note_path = printed
    end
  end
  vim.cmd.edit(vim.fn.fnameescape(note_path))
end

function M.pick(include_past)
  local cards, err = M.load_cards(include_past)
  if not cards then
    vim.notify(err, vim.log.levels.ERROR)
    return
  end

  local items = {}
  for _, c in ipairs(cards) do
    local note_path = NOTES_DIR .. '/' .. c.uuid .. '.md'
    local has_file = c.has_note and vim.fn.filereadable(note_path) == 1
    local item = {
      text = format_card(c),
      card = c,
    }
    if has_file then
      item.file = note_path
    else
      item.preview = {
        text = card_preview_text(c),
        ft = 'markdown',
      }
    end
    table.insert(items, item)
  end

  Snacks.picker.pick {
    title = include_past and 'Waybill Notes (all)' or 'Waybill Notes (active)',
    items = items,
    format = function(item)
      return { { item.text } }
    end,
    preview = function(ctx)
      if ctx.item.file then
        Snacks.picker.preview.file(ctx)
      else
        Snacks.picker.preview.preview(ctx)
      end
    end,
    confirm = function(picker, item)
      picker:close()
      if item and item.card then
        open_card_note(item.card)
      end
    end,
  }
end

function M.add()
  local full = vim.fn.expand '%:p'
  local ref = nil
  if full ~= '' then
    local root = vim.fs.root(0, '.git')
    local rel = (root and vim.startswith(full, root .. '/')) and full:sub(#root + 2) or full
    ref = rel .. ':' .. vim.fn.line '.'
  end

  Snacks.input({
    prompt = 'Waybill add ([project:] title)',
  }, function(input)
    if not input or vim.trim(input) == '' then
      return
    end
    local project, title = input:match '^([%w._-]+):%s+(.+)$'
    if not title then
      title = vim.trim(input)
    end
    local cmd = { 'waybill', 'add' }
    if project then
      vim.list_extend(cmd, { '--project', project })
    end
    if ref then
      vim.list_extend(cmd, { '--ref', ref })
    end
    vim.list_extend(cmd, { '--', title })

    local res = vim.system(cmd, { text = true }):wait()
    local msg = vim.trim((res.stdout or '') .. '\n' .. (res.stderr or ''))
    local level = res.code == 0 and vim.log.levels.INFO or vim.log.levels.ERROR
    vim.notify(msg ~= '' and msg or ('waybill add exited ' .. res.code), level)
  end)
end

function M.setup()
  vim.api.nvim_create_user_command('WaybillNotes', function(opts)
    M.pick(opts.bang)
  end, { bang = true, desc = 'Pick Waybill task note (! includes past lane)' })

  vim.api.nvim_create_user_command('WaybillAdd', function()
    M.add()
  end, { desc = 'Add Waybill task referencing current file:line' })

  vim.keymap.set('n', '<leader>nw', '<cmd>WaybillNotes<CR>', { desc = 'Waybill notes' })
  vim.keymap.set('n', '<leader>na', '<cmd>WaybillAdd<CR>', { desc = 'Waybill add task' })
end

return M

local M = {}

function M.load_recordings()
  local res = vim.system({ 'logbook', 'list', '--json' }, { text = true }):wait()
  if res.code ~= 0 then
    return nil, 'logbook list failed: ' .. vim.trim(res.stderr or '')
  end
  local ok, data = pcall(vim.json.decode, res.stdout or '')
  if not ok or type(data) ~= 'table' then
    return nil, 'failed to parse logbook list JSON'
  end

  local ready = vim.tbl_filter(function(r)
    return r.transcript == 'ready' and type(r.transcript_path) == 'string' and r.transcript_path ~= ''
  end, data)

  table.sort(ready, function(a, b)
    return (a.started or 0) > (b.started or 0)
  end)

  return ready, nil
end

local function format_recording(r)
  local started = math.floor(r.started or 0)
  local ts = started > 0 and os.date('%Y-%m-%d %H:%M', started) or 'unknown time'
  local mins = math.max(1, math.floor(((r.length or 0) / 60) + 0.5))
  local marks = r.marks or 0
  return string.format('%s  %3dm  (%d marks)', ts, mins, marks)
end

function M.pick()
  local recordings, err = M.load_recordings()
  if not recordings then
    vim.notify(err, vim.log.levels.ERROR)
    return
  end
  if #recordings == 0 then
    vim.notify('No ready Logbook transcripts found', vim.log.levels.INFO)
    return
  end

  local items = {}
  for _, r in ipairs(recordings) do
    table.insert(items, {
      text = format_recording(r),
      file = r.transcript_path,
      recording = r,
    })
  end

  Snacks.picker.pick {
    title = 'Logbook Transcripts',
    items = items,
    format = function(item)
      return { { item.text } }
    end,
    actions = {
      copy_path = function(_, item)
        if item and item.file then
          vim.fn.setreg('+', item.file)
          vim.notify('Copied ' .. item.file, vim.log.levels.INFO)
        end
      end,
    },
    win = {
      input = {
        keys = {
          ['<C-y>'] = { 'copy_path', mode = { 'n', 'i' } },
        },
      },
    },
    confirm = function(picker, item)
      picker:close()
      if item and item.file then
        vim.cmd.edit(vim.fn.fnameescape(item.file))
      end
    end,
  }
end

function M.mark()
  local res = vim.system({ 'logbook', 'mark' }, { text = true }):wait()
  local msg = vim.trim((res.stdout or '') .. '\n' .. (res.stderr or ''))
  local level = res.code == 0 and vim.log.levels.INFO or vim.log.levels.ERROR
  vim.notify(msg ~= '' and msg or ('logbook mark exited ' .. res.code), level)
end

function M.setup()
  vim.api.nvim_create_user_command('LogbookTranscripts', function()
    M.pick()
  end, { desc = 'Pick ready Logbook meeting transcript' })

  vim.api.nvim_create_user_command('LogbookMark', function()
    M.mark()
  end, { desc = 'Add a mark to the active Logbook meeting recording' })

  vim.keymap.set('n', '<leader>nt', '<cmd>LogbookTranscripts<CR>', { desc = 'Logbook transcripts' })
  vim.keymap.set('n', '<leader>nm', '<cmd>LogbookMark<CR>', { desc = 'Logbook mark meeting' })
end

return M

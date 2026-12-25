local map = vim.keymap.set
local quick = vim.g.nvim_quick

-- Core
map('n', '<leader>L', '<cmd>Lazy<CR>', { desc = 'Open lazy plugin manager' })
map('n', '<leader>cd', '<cmd>cd %:p:h<CR><cmd>pwd<CR>', { desc = 'cd to current file directory' })
map('n', '<Esc>', '<cmd>nohlsearch<CR>', { desc = 'Clear search highlight' })

-- Pickers (Snacks.picker works in both quick and tiled modes)
map('n', '<leader>T', function()
  Snacks.picker()
end, { desc = 'Open picker list' })
map('n', '<leader>ff', function()
  Snacks.picker.files()
end, { desc = 'Find files' })
map('n', '<leader>fl', function()
  Snacks.picker.lines()
end, { desc = 'Find lines in buffer' })
map('n', '<leader>fg', function()
  Snacks.picker.grep()
end, { desc = 'Grep files' })
map('n', '<leader>fr', function()
  Snacks.picker.recent()
end, { desc = 'Recent files' })
map('n', '<leader>bs', function()
  Snacks.picker.buffers()
end, { desc = 'List buffers' })
map('n', '<leader>xx', function()
  Snacks.picker.diagnostics()
end, { desc = 'Workspace diagnostics' })
map('n', '<leader>xX', function()
  Snacks.picker.diagnostics_buffer()
end, { desc = 'Buffer diagnostics' })
map('n', '<leader>uC', function()
  Snacks.picker.colorschemes()
end, { desc = 'Pick colorscheme' })

-- Themes
map({ 'n', 'v' }, '<leader>e', function()
  local light = 'catppuccin-latte'
  vim.cmd.colorscheme((vim.g.colors_name == light) and 'nord' or light)
end, { desc = 'Toggle light/dark theme' })

-- Windows
map('n', '<leader>nj', '<cmd>rightbelow sb #<CR>', { desc = 'Open split below' })
map('n', '<leader>nk', '<cmd>leftabove sb #<CR>', { desc = 'Open split above' })
map('n', '<leader>nh', '<cmd>vert leftabove sb #<CR>', { desc = 'Open split left' })
map('n', '<leader>nl', '<cmd>vert rightbelow sb #<CR>', { desc = 'Open split right' })
map('n', '<leader>j', '<C-w>j', { desc = 'Focus window below' })
map('n', '<leader>l', '<C-w>l', { desc = 'Focus window right' })
map('n', '<leader>h', '<C-w>h', { desc = 'Focus window left' })
map('n', '<leader>k', '<C-w>k', { desc = 'Focus window above' })
map('n', '<leader>mk', '<C-w>K', { desc = 'Move window up' })
map('n', '<leader>mj', '<C-w>J', { desc = 'Move window down' })
map('n', '<leader>mh', '<C-w>H', { desc = 'Move window left' })
map('n', '<leader>ml', '<C-w>L', { desc = 'Move window right' })

-- Buffers
map('n', '<leader>bn', '<cmd>new<CR>', { desc = 'New empty buffer' })
map('n', '<leader>bq', function()
  Snacks.bufdelete()
end, { desc = 'Delete buffer' })

-- Tiled-only UI mappings
if not quick then
  map('n', '\\', function()
    Snacks.explorer()
  end, { desc = 'Toggle file explorer' })
  map('n', '<leader>\\', function()
    Snacks.explorer.reveal()
  end, { desc = 'Reveal file in explorer' })
  map('n', '<leader>uu', '<cmd>Undotree<CR>', { desc = 'Toggle undotree' })
  map('n', '<leader>mf', function()
    Snacks.zen.zoom()
  end, { desc = 'Toggle window zoom' })
  map('n', '<leader>bl', '<cmd>BufferLineCycleNext<CR>', { desc = 'Next buffer tab' })
  map('n', '<leader>bh', '<cmd>BufferLineCyclePrev<CR>', { desc = 'Previous buffer tab' })
end

-- Terminals
map('t', '<C-j>', '<C-\\><C-n><C-w>j', { desc = 'Jump from terminal to window below' })
map('t', '<C-l>', '<C-\\><C-n><C-w>l', { desc = 'Jump from terminal to right window' })
map('t', '<C-h>', '<C-\\><C-n><C-w>h', { desc = 'Jump from terminal to left window' })
map('t', '<C-k>', '<C-\\><C-n><C-w>k', { desc = 'Jump from terminal to window above' })

-- Markdown
map('n', '<leader>mt', '<cmd>RenderMarkdown toggle<CR>', { desc = 'Toggle markdown preview' })

-- Agent-context yank helpers (both quick and tiled modes)
local function copy_location(absolute)
  local full = vim.fn.expand '%:p'
  if full == '' then
    vim.notify('No file path for current buffer', vim.log.levels.WARN)
    return
  end

  local path = full
  if not absolute then
    local root = vim.fs.root(0, '.git')
    if root and vim.startswith(full, root .. '/') then
      path = full:sub(#root + 2)
    end
  end

  local mode = vim.fn.mode()
  local loc
  if mode == 'v' or mode == 'V' or mode == '\22' then
    local l1 = vim.fn.line 'v'
    local l2 = vim.fn.line '.'
    if l1 > l2 then
      l1, l2 = l2, l1
    end
    loc = l1 == l2 and (path .. ':' .. l1) or (path .. ':' .. l1 .. '-' .. l2)
  else
    loc = path .. ':' .. vim.fn.line '.'
  end

  vim.fn.setreg('+', loc)
  vim.notify('Copied ' .. loc, vim.log.levels.INFO)
end

map({ 'n', 'v' }, '<leader>yr', function()
  copy_location(false)
end, { desc = 'Copy repo-relative path:line' })

map({ 'n', 'v' }, '<leader>yR', function()
  copy_location(true)
end, { desc = 'Copy absolute path:line' })

map('n', '<leader>yd', function()
  local file = vim.fn.expand '%:p'
  if file == '' then
    vim.notify('No file path for current buffer', vim.log.levels.WARN)
    return
  end
  local dir = vim.fn.fnamemodify(file, ':h')
  local res = vim.system({ 'git', '-C', dir, 'diff', '--', file }, { text = true }):wait()
  if res.code ~= 0 then
    vim.notify('git diff failed: ' .. (res.stderr or ''), vim.log.levels.ERROR)
    return
  end
  local out = res.stdout or ''
  if out == '' then
    vim.notify('No unstaged diff for current file', vim.log.levels.INFO)
    return
  end
  vim.fn.setreg('+', out)
  local _, lines = out:gsub('\n', '\n')
  vim.notify('Copied git diff (' .. lines .. ' lines)', vim.log.levels.INFO)
end, { desc = 'Copy current file unstaged git diff' })

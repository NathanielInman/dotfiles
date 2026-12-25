local opt = vim.opt
local o = vim.o
local g = vim.g

-- ------------------------------------------------------------------
-- Base editor options
-- ------------------------------------------------------------------
o.laststatus = 3 -- global statusline
o.showmode = false -- mode is shown in lualine (re-enabled in quick mode)
o.splitkeep = 'screen'

o.clipboard = 'unnamedplus'
o.cursorline = true
o.cursorlineopt = 'number'

-- Indenting
o.expandtab = true
o.shiftwidth = 2
o.smartindent = true
o.tabstop = 2
o.softtabstop = 2

opt.fillchars = { eob = ' ' }
o.ignorecase = true
o.smartcase = true
o.mouse = 'a'

-- Numbers
o.number = true
o.relativenumber = true
o.numberwidth = 2
o.ruler = false

opt.shortmess:append 'sI' -- disable nvim intro

o.signcolumn = 'yes'
o.splitbelow = true
o.splitright = true
o.timeoutlen = 400
o.undofile = true
o.updatetime = 250 -- also used by gitsigns and CursorHold autoreload
o.winborder = 'rounded' -- global default border for floating windows

-- wrap to previous/next line with h/l and arrows at line edges
opt.whichwrap:append '<>[]hl'

-- disable unused default providers
g.loaded_node_provider = 0
g.loaded_python3_provider = 0
g.loaded_perl_provider = 0
g.loaded_ruby_provider = 0

-- add binaries installed by mason.nvim to PATH
vim.env.PATH = vim.fn.stdpath 'data' .. '/mason/bin:' .. vim.env.PATH

-- ------------------------------------------------------------------
-- Personal overrides
-- ------------------------------------------------------------------

-- Disable neovim's built-in markdown 4-space indentation
vim.g.markdown_recommended_style = 0

opt.guifont = 'PragmataPro Liga:h16'

-- Show hidden characters in code/config buffers (turned off in markdown ftplugin)
opt.list = true
opt.listchars = {
  eol = '¬',
  nbsp = '¤',
  space = '⋅',
  trail = '•',
  tab = '››',
  extends = '…',
  precedes = '…',
  conceal = '‡',
}

-- highlight the matched bracket
opt.showmatch = true

-- keep context visible while scrolling
opt.scrolloff = 15

-- persist buffer/window/local options in sessions
opt.sessionoptions = 'blank,buffers,curdir,folds,help,tabpages,winsize,winpos,terminal,localoptions'

-- Nord terminal colors
vim.g.terminal_color_0 = '#3b4252'
vim.g.terminal_color_1 = '#bf616a'
vim.g.terminal_color_2 = '#a3be8c'
vim.g.terminal_color_3 = '#ebcb8b'
vim.g.terminal_color_4 = '#81a1c1'
vim.g.terminal_color_5 = '#b48ead'
vim.g.terminal_color_6 = '#88c0d0'
vim.g.terminal_color_7 = '#e5e9f0'
vim.g.terminal_color_8 = '#4c566a'
vim.g.terminal_color_9 = '#bf616a'
vim.g.terminal_color_10 = '#a3be8c'
vim.g.terminal_color_11 = '#ebcb8b'
vim.g.terminal_color_12 = '#81a1c1'
vim.g.terminal_color_13 = '#b48ead'
vim.g.terminal_color_14 = '#8fbcbb'
vim.g.terminal_color_15 = '#eceff4'

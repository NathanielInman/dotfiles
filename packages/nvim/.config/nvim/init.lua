vim.g.mapleader = ' '
vim.g.maplocalleader = ','

-- Quick mode (NVIM_QUICK=1): ultra-trimmed profile for floating popups,
-- git commits, and rapid single-file edits. Tiled mode gets the full setup.
vim.g.nvim_quick = vim.env.NVIM_QUICK == '1'

require 'options'
require 'configs.neovide'

-- bootstrap lazy.nvim
local lazypath = vim.fn.stdpath 'data' .. '/lazy/lazy.nvim'

if not vim.uv.fs_stat(lazypath) then
  local repo = 'https://github.com/folke/lazy.nvim.git'
  vim.fn.system { 'git', 'clone', '--filter=blob:none', repo, '--branch=stable', lazypath }
end

vim.opt.rtp:prepend(lazypath)

local lazy_config = require 'configs.lazy'

-- load plugins (colorscheme is loaded by lua/plugins/theme.lua at priority 1000)
require('lazy').setup({
  { import = 'plugins' },
}, lazy_config)

-- built-in Neovim 0.12/0.13 opt packages
pcall(vim.cmd.packadd, 'nohlsearch')
pcall(vim.cmd.packadd, 'cfilter')

if vim.g.nvim_quick then
  -- native Neovim 0.13 completion and lightweight statusline in quick mode
  vim.o.autocomplete = true
  vim.o.completeopt = 'menu,menuone,noselect,fuzzy,popup'
  vim.o.pumborder = 'rounded'
  vim.o.statusline = ' [QUICK] %f %m%r%=%y  %l:%c  %p%% '
  vim.o.showmode = true
else
  pcall(vim.cmd.packadd, 'nvim.undotree')
  pcall(vim.cmd.packadd, 'nvim.difftool')
  pcall(function()
    require('vim._core.ui2').enable { msg = { targets = 'cmd' } }
  end)
end

require 'autocmds'

vim.schedule(function()
  require 'mappings'
  if not vim.g.nvim_quick then
    require 'lamproom'
  end
end)

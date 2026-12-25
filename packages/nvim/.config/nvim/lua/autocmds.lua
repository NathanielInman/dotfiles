local autocmd = vim.api.nvim_create_autocmd

-- briefly highlight yanked text
autocmd('TextYankPost', {
  group = vim.api.nvim_create_augroup('highlight_yank', { clear = true }),
  callback = function()
    vim.hl.on_yank { timeout = 200 }
  end,
})

-- reload buffers modified on disk by external agents (T3 Code, Claude, Antigravity)
local reload_group = vim.api.nvim_create_augroup('agent_autoreload', { clear = true })
autocmd({ 'FocusGained', 'BufEnter', 'CursorHold', 'TermClose' }, {
  group = reload_group,
  callback = function()
    if vim.fn.mode() ~= 'c' and vim.bo.buftype == '' then
      pcall(vim.cmd, 'checktime')
    end
  end,
})
autocmd('FileChangedShellPost', {
  group = reload_group,
  callback = function()
    vim.notify('File reloaded from disk', vim.log.levels.INFO)
  end,
})

-- Godot resource/shader and .env.* filetypes
vim.filetype.add {
  extension = {
    tscn = 'godot_resource',
    tres = 'godot_resource',
    gdshader = 'gdshader',
  },
  pattern = {
    ['%.env%..*'] = 'sh',
  },
}

-- protect structured Waybill notes and Logbook transcripts from autoformatting
-- (applies in both quick and tiled modes)
autocmd({ 'BufReadPost', 'BufNewFile' }, {
  group = vim.api.nvim_create_augroup('lamproom_prose_guards', { clear = true }),
  pattern = {
    '*/Sites/tasks/notes/*.md',
    '*/Audio/meetings/*/transcript.md',
  },
  callback = function(args)
    vim.b[args.buf].disable_autoformat = true
  end,
})

-- NOTE: treesitter highlighting is started per-buffer by a FileType autocmd
-- in lua/plugins/treesitter.lua (nvim-treesitter main branch API).

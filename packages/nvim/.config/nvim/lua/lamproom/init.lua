-- Lamproom integrations (Waybill notes, Logbook transcripts, cross-notes grep).
-- Loaded only in tiled mode; quick-mode prose guards live in lua/autocmds.lua.
require('lamproom.waybill').setup()
require('lamproom.logbook').setup()

local note_roots = {
  vim.fn.expand '~/Sites/notes',
  vim.fn.expand '~/Sites/tasks/notes',
  vim.fn.expand '~/Audio/meetings',
}

local function existing_roots()
  return vim.tbl_filter(function(dir)
    return vim.fn.isdirectory(dir) == 1
  end, note_roots)
end

vim.api.nvim_create_user_command('NotesGrep', function()
  local dirs = existing_roots()
  if #dirs == 0 then
    vim.notify('No notes directories found', vim.log.levels.WARN)
    return
  end
  Snacks.picker.grep {
    dirs = dirs,
    title = 'Notes + Waybill + Logbook',
  }
end, { desc = 'Grep across notes, Waybill task notes, and Logbook transcripts' })

vim.keymap.set('n', '<leader>ng', '<cmd>NotesGrep<CR>', { desc = 'Grep all notes' })
vim.keymap.set('n', '<leader>nd', function()
  vim.cmd.edit(vim.fn.expand '~/Sites/notes/dt_frontend_todos.md')
end, { desc = 'Open dt_frontend_todos.md' })

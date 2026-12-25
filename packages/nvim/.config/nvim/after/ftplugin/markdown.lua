vim.opt_local.tabstop = 2
vim.opt_local.shiftwidth = 2
vim.opt_local.softtabstop = 2
vim.opt_local.expandtab = true

-- Prose ergonomics for notes, plans, and transcripts
vim.opt_local.wrap = true
vim.opt_local.linebreak = true
vim.opt_local.breakindent = true
vim.opt_local.list = false
vim.opt_local.conceallevel = 2
vim.opt_local.spell = true
vim.opt_local.spelllang = 'en_us'

-- Disable legacy regex markdown syntax (Treesitter + render-markdown handle it)
vim.bo.syntax = 'off'

local function map(mode, lhs, rhs, opts)
  opts = vim.tbl_extend('force', { buffer = true, silent = true }, opts or {})
  vim.keymap.set(mode, lhs, rhs, opts)
end

-- Display-line vertical movement when no count is given
map({ 'n', 'x' }, 'j', "v:count == 0 ? 'gj' : 'j'", { expr = true, desc = 'Down (visual line)' })
map({ 'n', 'x' }, 'k', "v:count == 0 ? 'gk' : 'k'", { expr = true, desc = 'Up (visual line)' })

-- Toggle markdown task checkbox on current line
map('n', '<leader>mx', function()
  local line = vim.api.nvim_get_current_line()
  local updated
  if line:match '^%s*[-*+] %[ %]' then
    updated = line:gsub('(%[) (%])', '%1x%2', 1)
  elseif line:match '^%s*[-*+] %[[xX]%]' then
    updated = line:gsub('(%[)[xX](%])', '%1 %2', 1)
  elseif line:match '^%s*[-*+] ' then
    updated = line:gsub('^(%s*[-*+] )', '%1[ ] ', 1)
  else
    updated = '- [ ] ' .. line
  end
  vim.api.nvim_set_current_line(updated)
end, { desc = 'Toggle markdown checkbox' })

-- Heading navigation (overrides snacks.words inside markdown buffers)
map('n', ']]', function()
  vim.fn.search('^#\\+ ', 'W')
end, { desc = 'Next markdown heading' })
map('n', '[[', function()
  vim.fn.search('^#\\+ ', 'bW')
end, { desc = 'Prev markdown heading' })

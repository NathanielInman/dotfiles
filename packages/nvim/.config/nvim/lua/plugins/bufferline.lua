return {
  -- Buffer tabs in tiled mode, shown only when more than one buffer is open.
  -- Navigated with <leader>bl / <leader>bh (see mappings.lua).
  {
    'akinsho/bufferline.nvim',
    cond = not vim.g.nvim_quick,
    dependencies = { 'nvim-tree/nvim-web-devicons' },
    event = 'VeryLazy',
    opts = {
      options = {
        always_show_bufferline = false,
        diagnostics = 'nvim_lsp',
      },
    },
  },
}

return {
  -- Buffer-style directory editing for surgical renames and moves (tiled mode).
  {
    'stevearc/oil.nvim',
    cond = not vim.g.nvim_quick,
    dependencies = { 'nvim-tree/nvim-web-devicons' },
    cmd = 'Oil',
    keys = {
      { '-', '<cmd>Oil<CR>', desc = 'Open parent directory (Oil)' },
    },
    opts = {
      default_file_explorer = false,
      view_options = {
        show_hidden = true,
      },
    },
  },
}

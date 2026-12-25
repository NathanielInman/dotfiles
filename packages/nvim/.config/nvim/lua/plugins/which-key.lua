return {
  {
    'folke/which-key.nvim',
    cond = not vim.g.nvim_quick,
    event = 'VeryLazy',
    opts = {
      spec = {
        { '<leader>b', group = 'Buffers' },
        { '<leader>c', group = 'Code' },
        { '<leader>f', group = 'Find' },
        { '<leader>g', group = 'Git' },
        { '<leader>m', group = 'Markdown/Window' },
        { '<leader>n', group = 'Notes/Lamproom' },
        { '<leader>u', group = 'Toggle/UI' },
        { '<leader>w', group = 'Session' },
        { '<leader>x', group = 'Diagnostics' },
        { '<leader>y', group = 'Yank/Agent' },
      },
    },
  },
}

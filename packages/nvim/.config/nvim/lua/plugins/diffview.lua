return {
  -- Multi-file diff and history review for agent edits (tiled mode).
  {
    'sindrets/diffview.nvim',
    cond = not vim.g.nvim_quick,
    cmd = { 'DiffviewOpen', 'DiffviewClose', 'DiffviewFileHistory' },
    keys = {
      { '<leader>gv', '<cmd>DiffviewOpen<CR>', desc = 'Diffview working tree' },
      {
        '<leader>gV',
        function()
          local res = vim.system({ 'git', 'rev-parse', '--verify', '--quiet', 'origin/main' }):wait()
          local base = res.code == 0 and 'origin/main' or 'origin/master'
          vim.cmd('DiffviewOpen ' .. base .. '...HEAD')
        end,
        desc = 'Diffview branch vs origin',
      },
      { '<leader>gh', '<cmd>DiffviewFileHistory %<CR>', desc = 'Diffview file history' },
    },
    opts = {},
  },
}

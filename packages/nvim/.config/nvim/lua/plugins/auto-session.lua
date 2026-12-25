return {
  -- Maintains sessions per folder in tiled mode (WS 5 notes and full repos),
  -- while suppressing scratch, worktree, and transient directories.
  {
    'rmagatti/auto-session',
    cond = not vim.g.nvim_quick,
    lazy = false,
    keys = {
      { '<leader>ws', '<cmd>AutoSession save<CR>', desc = 'Save session' },
      { '<leader>wd', '<cmd>AutoSession delete<CR>', desc = 'Session delete' },
      { '<leader>wf', '<cmd>AutoSession search<CR>', desc = 'Session load (pick)' },
      { '<leader>wl', '<cmd>AutoSession search<CR>', desc = 'Session load (pick)' },
      { '<leader>wr', '<cmd>AutoSession restore<CR>', desc = 'Session restore (cwd)' },
      { '<leader>wt', '<cmd>AutoSession toggle<CR>', desc = 'Toggle autosave' },
    },
    config = function()
      require('auto-session').setup {
        log_level = 'error',
        auto_restore = true,
        auto_save = true,
        auto_restore_last_session = false,
        git_use_branch_name = false,
        bypass_save_filetypes = { 'snacks_dashboard', 'gitcommit', 'gitrebase', 'diff' },
        suppressed_dirs = {
          '~/',
          '~/Downloads',
          '/tmp',
          '/tmp/*',
          '~/.t3/worktrees',
          '~/.t3/worktrees/*',
          '~/Audio/meetings',
          '~/Audio/meetings/*',
          '~/Sites/tasks/notes',
        },
      }
    end,
  },
}

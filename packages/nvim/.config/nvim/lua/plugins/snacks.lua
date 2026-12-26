local quick = vim.g.nvim_quick

local opts = {
  bigfile = { enabled = true },
  quickfile = { enabled = true },
  input = { enabled = true },
  notifier = {
    enabled = true,
    timeout = 3000,
  },
  picker = {
    ui_select = true,
  },
  bufdelete = { enabled = true },
  -- Disabled in quick mode for minimal startup and chrome
  dashboard = { enabled = false },
  explorer = { enabled = false },
  indent = { enabled = false },
  scope = { enabled = false },
  scroll = { enabled = false },
  statuscolumn = { enabled = false },
  words = { enabled = false },
  zen = { enabled = false },
}

if not quick then
  opts.explorer = { replace_netrw = false }
  -- Close the explorer after opening a file, as nvim-tree's quit_on_open did
  opts.picker.sources = {
    explorer = {
      jump = { close = true },
    },
  }
  opts.indent = { enabled = true }
  opts.scroll = { enabled = true }
  opts.statuscolumn = { enabled = true }
  opts.words = { enabled = true }
  opts.zen = {
    win = {
      width = 100,
    },
  }
  opts.dashboard = {
    enabled = true,
    preset = {
      keys = {
        { icon = ' ', key = 'f', desc = 'Find File', action = ':lua Snacks.picker.files()' },
        { icon = ' ', key = 'g', desc = 'Grep All Notes', action = ':NotesGrep' },
        { icon = ' ', key = 'w', desc = 'Waybill Notes', action = ':WaybillNotes' },
        { icon = ' ', key = 'l', desc = 'Logbook Transcripts', action = ':LogbookTranscripts' },
        { icon = ' ', key = 'd', desc = 'Agent Diff', action = ':DiffviewOpen' },
        { icon = ' ', key = 'r', desc = 'Recent Files', action = ':lua Snacks.picker.recent()' },
        { icon = ' ', key = 'q', desc = 'Quit', action = ':qa' },
      },
    },
  }
end

local keys = {
  {
    '<leader>.',
    function()
      Snacks.scratch()
    end,
    desc = 'Toggle Scratch Buffer',
  },
  {
    '<leader>S',
    function()
      Snacks.scratch.select()
    end,
    desc = 'Select Scratch Buffer',
  },
  {
    '<leader>ns',
    function()
      Snacks.notifier.show_history()
    end,
    desc = 'Notification History',
  },
  {
    '<leader>nc',
    function()
      Snacks.notifier.hide()
    end,
    desc = 'Clear All Notifications',
  },
  {
    '<leader>bd',
    function()
      Snacks.bufdelete()
    end,
    desc = 'Delete Buffer',
  },
  {
    '<leader>cR',
    function()
      Snacks.rename.rename_file()
    end,
    desc = 'Rename File',
  },
  {
    '<leader>gB',
    function()
      Snacks.gitbrowse()
    end,
    desc = 'Git Browse',
    mode = { 'n', 'v' },
  },
  {
    '<leader>gb',
    function()
      Snacks.git.blame_line()
    end,
    desc = 'Git Blame Line',
  },
  {
    '<leader>gf',
    function()
      Snacks.lazygit.log_file()
    end,
    desc = 'Lazygit Current File History',
  },
  {
    '<leader>gg',
    function()
      Snacks.lazygit()
    end,
    desc = 'Lazygit',
  },
  {
    '<leader>gl',
    function()
      Snacks.lazygit.log()
    end,
    desc = 'Lazygit Log (cwd)',
  },
  {
    '<leader>gt',
    function()
      Snacks.picker.git_status()
    end,
    desc = 'Git Status Picker',
  },
  {
    '<leader>gF',
    function()
      Snacks.picker.git_diff()
    end,
    desc = 'Git Diff Picker',
  },
  {
    '<leader>t',
    function()
      Snacks.terminal()
    end,
    desc = 'Toggle Terminal',
  },
}

if not quick then
  vim.list_extend(keys, {
    {
      '<leader>z',
      function()
        Snacks.zen()
      end,
      desc = 'Toggle Zen Mode',
    },
    {
      '<leader>mz',
      function()
        Snacks.zen.zoom()
      end,
      desc = 'Toggle Zoom',
    },
    {
      ']]',
      function()
        Snacks.words.jump(vim.v.count1)
      end,
      desc = 'Next Reference',
      mode = { 'n', 't' },
    },
    {
      '[[',
      function()
        Snacks.words.jump(-vim.v.count1)
      end,
      desc = 'Prev Reference',
      mode = { 'n', 't' },
    },
  })
end

return {
  {
    'folke/snacks.nvim',
    priority = 1000,
    lazy = false,
    opts = opts,
    keys = keys,
    init = function()
      vim.api.nvim_create_autocmd('User', {
        pattern = 'VeryLazy',
        callback = function()
          _G.dd = function(...)
            Snacks.debug.inspect(...)
          end
          _G.bt = function()
            Snacks.debug.backtrace()
          end
          vim.print = _G.dd

          Snacks.toggle.option('spell', { name = 'Spelling' }):map '<leader>us'
          Snacks.toggle.option('wrap', { name = 'Wrap' }):map '<leader>uw'
          Snacks.toggle.option('relativenumber', { name = 'Relative Number' }):map '<leader>uL'
          Snacks.toggle.diagnostics():map '<leader>ud'
          Snacks.toggle.line_number():map '<leader>ul'
          Snacks.toggle
            .option('conceallevel', { off = 0, on = vim.o.conceallevel > 0 and vim.o.conceallevel or 2 })
            :map '<leader>uc'
          Snacks.toggle.treesitter():map '<leader>uT'
          Snacks.toggle.option('background', { off = 'light', on = 'dark', name = 'Dark Background' }):map '<leader>ub'

          if not quick then
            Snacks.toggle.inlay_hints():map '<leader>uh'
            Snacks.toggle.indent():map '<leader>ug'
            Snacks.toggle.dim():map '<leader>uD'
            Snacks.toggle
              .new({
                name = 'Autoformat on Save',
                get = function()
                  return not vim.g.disable_autoformat
                end,
                set = function(state)
                  vim.g.disable_autoformat = not state
                end,
              })
              :map '<leader>uf'
          end
        end,
      })
    end,
  },
}

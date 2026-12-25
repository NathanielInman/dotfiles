return {
  -- Nord is the sole eager colorscheme (matches desktop Nord and persisted choice).
  -- catppuccin and onedark stay lazy and load only when picked (<leader>uC) or toggled (<leader>e).
  {
    'gbprod/nord.nvim',
    lazy = false,
    priority = 1000,
    opts = {
      -- keep the custom Nord terminal colors set in options.lua
      terminal_colors = false,
      styles = {
        comments = { italic = true },
      },
    },
    config = function(_, opts)
      require('nord').setup(opts)

      local persist = require 'configs.theme-persist'

      vim.api.nvim_create_autocmd('ColorScheme', {
        callback = function(ev)
          persist.save(ev.match or vim.g.colors_name)
        end,
      })

      local saved = persist.load()
      if not (saved and pcall(vim.cmd.colorscheme, saved)) then
        vim.cmd.colorscheme 'nord'
      end
    end,
  },
  {
    'catppuccin/nvim',
    name = 'catppuccin',
    lazy = true,
    opts = {
      flavour = 'mocha',
      background = { light = 'latte', dark = 'mocha' },
      term_colors = false,
      styles = {
        comments = { 'italic' },
      },
      integrations = {
        blink_cmp = true,
        diffview = true,
        flash = true,
        gitsigns = true,
        markdown = true,
        mason = true,
        native_lsp = { enabled = true },
        render_markdown = true,
        snacks = true,
        treesitter = true,
        which_key = true,
      },
    },
    config = function(_, opts)
      require('catppuccin').setup(opts)
    end,
  },
  {
    'navarasu/onedark.nvim',
    lazy = true,
    opts = {
      style = 'dark',
      term_colors = false,
      code_style = {
        comments = 'italic',
      },
    },
    config = function(_, opts)
      require('onedark').setup(opts)
    end,
  },
}

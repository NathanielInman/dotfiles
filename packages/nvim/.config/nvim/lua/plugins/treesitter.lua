return {
  {
    'nvim-treesitter/nvim-treesitter',
    branch = 'main',
    lazy = false,
    build = ':TSUpdate',
    config = function()
      local parsers = {
        'bash',
        'c_sharp',
        'css',
        'csv',
        'diff',
        'dockerfile',
        'eex',
        'elixir',
        'gdscript',
        'gdshader',
        'git_config',
        'git_rebase',
        'gitcommit',
        'go',
        'godot_resource',
        'gomod',
        'gosum',
        'gowork',
        'heex',
        'html',
        'ini',
        'java',
        'javascript',
        'json',
        'kotlin',
        'lua',
        'markdown',
        'markdown_inline',
        'nu',
        'regex',
        'rust',
        'scss',
        'sql',
        'toml',
        'typescript',
        'vim',
        'vue',
        'xml',
        'yaml',
      }

      vim.api.nvim_create_user_command('TSInstallMine', function()
        require('nvim-treesitter').install(parsers)
      end, { desc = 'Install configured Treesitter parsers' })

      vim.api.nvim_create_autocmd('FileType', {
        group = vim.api.nvim_create_augroup('treesitter_start', { clear = true }),
        callback = function(args)
          local lang = vim.treesitter.language.get_lang(vim.bo[args.buf].filetype)
          if lang and pcall(vim.treesitter.language.add, lang) then
            pcall(vim.treesitter.start, args.buf, lang)
          end
        end,
      })
    end,
  },
}

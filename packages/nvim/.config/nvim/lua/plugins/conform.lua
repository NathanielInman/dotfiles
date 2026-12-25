return {
  -- Code formatting in tiled mode. Skips markdown/yaml and protected Lamproom files;
  -- toggle globally with <leader>uf or invoke manually with <leader>fm.
  {
    'stevearc/conform.nvim',
    cond = not vim.g.nvim_quick,
    event = 'BufWritePre',
    cmd = 'ConformInfo',
    keys = {
      {
        '<leader>fm',
        function()
          require('conform').format { async = true, lsp_fallback = true }
        end,
        desc = 'Format buffer',
      },
    },
    opts = {
      formatters_by_ft = {
        cs = { 'csharpier' },
        java = { 'google-java-format' },
        kotlin = { 'ktlint' },
        rust = { 'rustfmt' },
        elixir = { 'mix' },
        eelixir = { 'mix' },
        heex = { 'mix' },
        go = { 'goimports', 'gofumpt' },
        lua = { 'stylua' },
        javascript = { 'biome' },
        typescript = { 'biome' },
        javascriptreact = { 'biome' },
        typescriptreact = { 'biome' },
        css = { 'biome' },
        json = { 'biome' },
        vue = { 'biome' },
        markdown = { 'prettier' },
        yaml = { 'prettier' },
        scss = { 'prettier' },
        html = { 'prettier' },
      },
      formatters = {
        biome = {
          -- use umbrella config as fallback when no local biome.json exists
          require_cwd = false,
          cwd = function(_, ctx)
            local root = vim.fs.root(ctx.filename, { 'biome.json', 'biome.jsonc' })
            if root then
              return root
            end
            local fallback = vim.env.HOME .. '/.config/biome'
            if vim.fn.isdirectory(fallback) == 1 then
              return fallback
            end
            return nil
          end,
        },
      },
      format_on_save = function(bufnr)
        if vim.g.disable_autoformat or vim.b[bufnr].disable_autoformat then
          return
        end
        local ft = vim.bo[bufnr].filetype
        if ft == 'markdown' or ft == 'yaml' then
          return
        end
        return { timeout_ms = 1000, lsp_fallback = true }
      end,
    },
  },
}

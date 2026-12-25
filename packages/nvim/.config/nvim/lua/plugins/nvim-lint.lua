return {
  -- Lightweight Biome linting on save in tiled mode (no markdownlint or heavy project linters).
  {
    'mfussenegger/nvim-lint',
    cond = not vim.g.nvim_quick,
    event = 'BufWritePost',
    opts = {
      linters_by_ft = {
        javascript = { 'biomejs' },
        typescript = { 'biomejs' },
        javascriptreact = { 'biomejs' },
        typescriptreact = { 'biomejs' },
        vue = { 'biomejs' },
        css = { 'biomejs' },
        json = { 'biomejs' },
      },
    },
    config = function(_, opts)
      local lint = require 'lint'
      lint.linters_by_ft = opts.linters_by_ft

      local function run_lint()
        local names = vim.list_extend({}, lint._resolve_linter_by_ft(vim.bo.filetype))
        if #names == 0 then
          return
        end

        local ctx = { filename = vim.api.nvim_buf_get_name(0) }
        ctx.dirname = vim.fn.fnamemodify(ctx.filename, ':h')
        names = vim.tbl_filter(function(name)
          local linter = lint.linters[name]
          if not linter or (type(linter) == 'table' and linter.condition and not linter.condition(ctx)) then
            return false
          end
          local cmd = type(linter) == 'table' and linter.cmd
          if type(cmd) == 'function' then
            cmd = cmd()
          end
          if cmd and type(cmd) == 'string' and vim.fn.executable(cmd) == 0 then
            return false
          end
          return true
        end, names)

        if #names > 0 then
          if vim.tbl_contains(names, 'biomejs') and lint.linters.biomejs then
            local fallback = vim.env.HOME .. '/.config/biome'
            local cfg = vim.fs.root(0, { 'biome.json', 'biome.jsonc' })
              or (vim.fn.isdirectory(fallback) == 1 and fallback or nil)
            lint.linters.biomejs.args = cfg and { 'lint', '--config-path', cfg } or { 'lint' }
          end
          lint.try_lint(names)
        end
      end

      vim.api.nvim_create_autocmd('BufWritePost', {
        group = vim.api.nvim_create_augroup('nvim-lint', { clear = true }),
        callback = run_lint,
      })
    end,
  },
}

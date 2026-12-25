return {
  -- Rust: rustaceanvim configures rust-analyzer itself (do NOT also set it up via
  -- nvim-lspconfig). Function form defers configs.lsp/blink.cmp loading until a
  -- Rust buffer actually opens, keeping startup zero-cost.
  {
    'mrcjkb/rustaceanvim',
    cond = not vim.g.nvim_quick,
    lazy = false, -- filetype plugin; wires itself up on rust buffers
    init = function()
      vim.g.rustaceanvim = function()
        local lsp = require 'configs.lsp'
        return {
          server = {
            auto_attach = function(bufnr)
              return not lsp.is_ephemeral_path(bufnr)
            end,
            capabilities = lsp.capabilities(),
            default_settings = {
              ['rust-analyzer'] = {
                -- Avoid spawning cargo clippy behind Switchyard's main line;
                -- invoke :RustLsp flyCheck manually when wanted.
                checkOnSave = false,
              },
            },
          },
        }
      end
    end,
  },
}

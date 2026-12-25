-- Shared LSP wiring for tiled long-form mode.
-- Capabilities are computed lazily so blink.cmp is never pulled in at startup.
local M = {}
local map = vim.keymap.set

function M.capabilities()
  local ok, blink = pcall(require, 'blink.cmp')
  if ok and type(blink.get_lsp_capabilities) == 'function' then
    return blink.get_lsp_capabilities()
  end
  return vim.lsp.protocol.make_client_capabilities()
end

function M.is_ephemeral_path(bufnr)
  if vim.g.lsp_allow_ephemeral then
    return false
  end
  bufnr = bufnr or 0
  local name = vim.api.nvim_buf_get_name(bufnr)
  local path = name ~= '' and vim.fn.fnamemodify(name, ':p') or vim.fn.getcwd()
  local worktrees = vim.fn.expand '~/.t3/worktrees/'
  return vim.startswith(path, worktrees) or vim.startswith(path, '/tmp/')
end

M.on_attach = function(_, bufnr)
  local function opts(desc)
    return { buffer = bufnr, desc = 'LSP ' .. desc }
  end

  -- Built-in 0.11/0.12 defaults are kept intact: grn (rename), gra (code action),
  -- grr (references), gri (implementation), grt (type def), grx (codelens),
  -- gO (symbols), K (hover), <C-s> (signature help).
  map('n', 'gD', vim.lsp.buf.declaration, opts 'Go to declaration')
  map('n', 'gd', vim.lsp.buf.definition, opts 'Go to definition')
  map('n', '<leader>D', vim.lsp.buf.type_definition, opts 'Go to type definition')
  map('n', '<leader>wa', vim.lsp.buf.add_workspace_folder, opts 'Add workspace folder')
  map('n', '<leader>ra', vim.lsp.buf.rename, opts 'Rename symbol')
  map({ 'n', 'v' }, '<leader>ca', vim.lsp.buf.code_action, opts 'Code action')
end

-- disable semantic tokens (kept from previous behavior)
M.on_init = function(client, _)
  if client:supports_method 'textDocument/semanticTokens' then
    client.server_capabilities.semanticTokensProvider = nil
  end
end

function M.diagnostic_config()
  local x = vim.diagnostic.severity
  vim.diagnostic.config {
    virtual_text = { prefix = '' },
    signs = { text = { [x.ERROR] = '󰅙', [x.WARN] = '', [x.INFO] = '󰋼', [x.HINT] = '󰌵' } },
    underline = true,
    float = { border = 'rounded' },
  }
end

-- Call once (from nvim-lspconfig's config) to install global defaults that all
-- servers inherit, the LspAttach keymaps, diagnostics, :LspOn/:LspOff, and lua_ls.
function M.setup()
  M.diagnostic_config()

  vim.api.nvim_create_autocmd('LspAttach', {
    group = vim.api.nvim_create_augroup('lsp_attach_keymaps', { clear = true }),
    callback = function(args)
      M.on_attach(nil, args.buf)
    end,
  })

  vim.lsp.config('*', { capabilities = M.capabilities(), on_init = M.on_init })

  -- lua_ls: lazydev.nvim supplies the Neovim runtime library, so keep this lean
  vim.lsp.config('lua_ls', {
    settings = {
      Lua = {
        runtime = { version = 'LuaJIT' },
        workspace = { checkThirdParty = false },
        format = { enable = false }, -- stylua via conform handles formatting
      },
    },
  })
  vim.lsp.enable 'lua_ls'

  vim.api.nvim_create_user_command('LspOn', function(opts)
    vim.g.lsp_allow_ephemeral = true
    if opts.args ~= '' then
      vim.lsp.enable(opts.args)
    end
    vim.api.nvim_exec_autocmds('FileType', { buffer = 0 })
    vim.notify('LSP enabled' .. (opts.args ~= '' and (' (' .. opts.args .. ')') or ''), vim.log.levels.INFO)
  end, { nargs = '?', desc = 'Enable LSP for current buffer (including ephemeral paths)' })

  vim.api.nvim_create_user_command('LspOff', function()
    local clients = vim.lsp.get_clients { bufnr = 0 }
    for _, client in ipairs(clients) do
      local attached = vim.tbl_keys(client.attached_buffers or {})
      if #attached > 1 then
        vim.lsp.buf_detach_client(0, client.id)
      else
        client:stop()
      end
    end
    vim.notify('Detached ' .. #clients .. ' LSP client(s)', vim.log.levels.INFO)
  end, { desc = 'Detach or stop LSP clients on current buffer' })
end

return M

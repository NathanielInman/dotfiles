return {
  -- C#: roslyn.nvim drives Microsoft's Roslyn language server in tiled mode.
  {
    'seblyng/roslyn.nvim',
    cond = not vim.g.nvim_quick,
    ft = { 'cs' },
    config = function()
      local lsp = require 'configs.lsp'
      if lsp.is_ephemeral_path(0) then
        return
      end
      vim.lsp.config('roslyn', {
        capabilities = lsp.capabilities(),
      })
      require('roslyn').setup {}
    end,
  },
}

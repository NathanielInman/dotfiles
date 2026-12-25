return {
  -- On-demand Mason package manager (no startup registry refresh or auto-install loop).
  {
    'williamboman/mason.nvim',
    cond = not vim.g.nvim_quick,
    cmd = { 'Mason', 'MasonInstall', 'MasonUpdate' },
    opts = {
      PATH = 'prepend',
      -- Crashdummyy registry provides the `roslyn` C# server (roslyn.nvim)
      registries = {
        'github:mason-org/mason-registry',
        'github:Crashdummyy/mason-registry',
      },
    },
  },
}

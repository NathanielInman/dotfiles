return {
  -- Java: nvim-jdtls drives the Eclipse JDT language server (started in after/ftplugin/java.lua).
  {
    'mfussenegger/nvim-jdtls',
    cond = not vim.g.nvim_quick,
    ft = { 'java' },
  },
}

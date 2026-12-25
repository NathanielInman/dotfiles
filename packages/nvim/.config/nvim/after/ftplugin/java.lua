-- Starts the Eclipse JDT language server for Java buffers (nvim-jdtls).
-- Disabled in quick mode and skipped in ephemeral worktrees unless forced.
if vim.g.nvim_quick then
  return
end

local ok, jdtls = pcall(require, 'jdtls')
if not ok then
  return
end

local lsp = require 'configs.lsp'
if lsp.is_ephemeral_path(0) then
  return
end

local root = vim.fs.root(0, { 'gradlew', 'mvnw', 'pom.xml', 'build.gradle', '.git' }) or vim.fn.getcwd()
local mason = vim.fn.stdpath 'data' .. '/mason'
-- one workspace dir per project so jdtls doesn't mix project state
local workspace = vim.fn.stdpath 'data' .. '/jdtls-workspace/' .. vim.fn.fnamemodify(root, ':p:h:t')

jdtls.start_or_attach {
  cmd = { mason .. '/bin/jdtls', '-data', workspace },
  root_dir = root,
  capabilities = lsp.capabilities(),
}

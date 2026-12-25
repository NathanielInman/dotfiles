return {
  -- Lualine statusline for tiled mode (quick mode uses lightweight built-in statusline).
  {
    'nvim-lualine/lualine.nvim',
    cond = not vim.g.nvim_quick,
    dependencies = { 'nvim-tree/nvim-web-devicons' },
    event = 'VeryLazy',
    opts = function()
      local function lsp_clients()
        local clients = vim.lsp.get_clients { bufnr = 0 }
        if #clients == 0 then
          return ''
        end
        if vim.o.columns > 100 then
          return 'LSP ~ ' .. clients[1].name
        end
        return 'LSP'
      end

      local function mc_count()
        local ns = vim.api.nvim_get_namespaces()['nvim.multicursor']
        if not ns then
          return ''
        end
        local ok, marks = pcall(vim.api.nvim_buf_get_extmarks, 0, ns, 0, -1, {})
        if ok and #marks > 0 then
          return 'MC x' .. (#marks + 1)
        end
        return ''
      end

      local function md_words()
        if vim.bo.filetype ~= 'markdown' then
          return ''
        end
        local words = vim.fn.wordcount().words
        local mins = math.max(1, math.ceil(words / 220))
        return words .. 'w ~' .. mins .. 'm'
      end

      return {
        options = {
          theme = 'auto',
          globalstatus = true,
          section_separators = { left = '', right = '' },
          component_separators = { left = '', right = '' },
        },
        sections = {
          lualine_a = { 'mode' },
          lualine_b = { 'branch', 'diff', 'diagnostics' },
          lualine_c = { { 'filename', path = 1 } },
          lualine_x = { mc_count, md_words, lsp_clients, 'filetype' },
          lualine_y = { 'progress' },
          lualine_z = { 'location' },
        },
      }
    end,
  },
}

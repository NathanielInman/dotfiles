# Neovim config

A standalone, `lazy.nvim`-based Neovim 0.13 configuration split into two profiles:

- **Quick / floating mode (`NVIM_QUICK=1`)**: launched via `nvim-quick`, `Super+Shift+Return`, `Super+T` floating kitty, and `git` (`editor = env NVIM_QUICK=1 nvim`). Disables all LSP plugins, `blink.cmp`, `conform.nvim`, `nvim-lint`, `auto-session`, `bufferline.nvim`, `lualine.nvim`, `which-key.nvim`, `diffview.nvim`, `oil.nvim`, `vim._core.ui2`, and Lamproom pickers. Uses Neovim 0.13 native `vim.o.autocomplete` with `pumborder = 'rounded'`, minimal `snacks.nvim`, `nord.nvim`, `nvim-treesitter`, `render-markdown.nvim`, `gitsigns.nvim`, `flash.nvim`, `nvim-autopairs`, and a lightweight `[QUICK]` statusline.
- **Tiled / long-form mode (default)**: used for WS 5 Neovide (`~/Sites/notes`), tiled Neovide, and tiled terminal `nvim`. Adds lazy-wired LSPs (with ephemeral worktree guards), slim `blink.cmp`, `snacks.nvim` (explorer, dashboard, G9-tuned zen width 100, picker, lazygit, toggles), `diffview.nvim`, `oil.nvim`, `conform.nvim` (toggleable format-on-save, skipping markdown/yaml and protected Lamproom files), `nvim-lint` (Biome on save), scoped `auto-session`, `bufferline.nvim` (hidden for single buffer), `lualine.nvim` (Markdown word count and Neovim 0.13 multicursor counter), `which-key.nvim`, Neovim 0.13 `vim._core.ui2`, built-in `:Undotree` and `:DiffTool`, and Lamproom pickers.

## Requirements

- **Neovim >= 0.13** (uses `vim.lsp.config`/`enable`, `vim.o.autocomplete`, `winborder`, `pumborder`, `vim._core.ui2`, `nvim.undotree`, `nvim.difftool`, `nohlsearch`, `cfilter`, native `Q` multicursor)
- **git**, **gcc**, **tree-sitter-cli** - for building Treesitter parsers (`:TSInstallMine`)
- **A Nerd Font** terminal (PragmataPro Liga icons in devicons and statusline)
- **ripgrep** / **fd** - used by `snacks.picker`
- Optional toolchains for tiled LSPs: JDK >= 17 (`jdtls`), `.NET SDK` (`roslyn`, `csharpier`), `elixir` (`lexical`, `mix`), `rustup` (`rustaceanvim`)

## Layout

- `init.lua` - mode detection (`vim.g.nvim_quick`), `options`, `configs.neovide`, lazy bootstrap, built-in opt packages, autocmds, scheduled mappings and Lamproom modules
- `lua/options.lua`, `lua/autocmds.lua`, `lua/mappings.lua` - core editor config, `checktime` external-edit reload, Godot/env filetypes, Lamproom prose guards, agent-context yank helpers
- `lua/configs/lazy.lua`, `lua/configs/lsp.lua`, `lua/configs/neovide.lua`, `lua/configs/theme-persist.lua` - lazy config, lazy LSP capabilities and `:LspOn`/`:LspOff`, Neovide tuning, persisted theme
- `lua/plugins/*.lua` - plugin specs (tiled-only specs carry `cond = not vim.g.nvim_quick`)
- `lua/lamproom/` - Waybill notes (`waybill.lua`), Logbook transcripts (`logbook.lua`), cross-notes grep (`init.lua`)
- `after/ftplugin/markdown.lua` - prose wrap, `linebreak`, `list = false`, `conceallevel = 2`, `spell`, `gj`/`gk`, checkbox toggle (`<leader>mx`), heading jumps (`]]`/`[[`), disables legacy regex markdown syntax
- `after/ftplugin/java.lua` - `nvim-jdtls` bootstrap (skipped in quick mode and ephemeral worktrees)

## Notable bindings

- **Pickers (both modes)**: `<leader>ff` files, `<leader>fg` grep, `<leader>fl` buffer lines, `<leader>fr` recent, `<leader>bs` buffers, `<leader>xx` / `<leader>xX` diagnostics, `<leader>uC` colorscheme, `<leader>T` picker list
- **Theme & UI**: `<leader>e` toggle `nord` / `catppuccin-latte`, `<Esc>` clear search highlight, `\` / `<leader>\` Snacks explorer (tiled), `-` Oil (tiled), `<leader>uu` Undotree (tiled), `<leader>uf` toggle autoformat on save (tiled)
- **Git & agent review**: `]h`/`[h` hunks, `<leader>gp` preview hunk inline, `<leader>gs`/`<leader>gr` stage/reset hunk, `<leader>gd`/`<leader>gD` diff against index/`HEAD~1`, `<leader>gb` blame, `<leader>gt` status picker, `<leader>gF` diff picker, `<leader>gg` lazygit, `<leader>gv`/`<leader>gV`/`<leader>gh` Diffview (tiled)
- **Agent-context yanks**: `<leader>yr` repo-relative `path:line`, `<leader>yR` absolute `path:line`, `<leader>yd` unstaged `git diff` of current file
- **Markdown**: `<leader>mt` toggle `render-markdown`, `<leader>mx` toggle checkbox, `]]`/`[[` jump headings, `gO` built-in outline
- **LSP (tiled)**: Neovim defaults kept (`grn`, `gra`, `grr`, `gri`, `grt`, `grx`, `gO`, `K`, `<C-s>`), plus `gd`, `gD`, `<leader>D`, `<leader>ra`, `<leader>ca`, `:LspOn [server]`, `:LspOff`
- **Lamproom (tiled)**: `<leader>nw` Waybill notes (`:WaybillNotes!`), `<leader>na` add Waybill task at `file:line`, `<leader>nt` Logbook transcripts, `<leader>nm` Logbook meeting mark, `<leader>ng` grep all notes (Notes + Waybill + Logbook), `<leader>nd` open `dt_frontend_todos.md`

## Helper scripts

- `nvim-quick [--term] [args...]` - opens a floating quick-edit window (`class = float-nvim`, `NVIM_QUICK=1`)
- `nvim-notes [file...]` - opens files in WS 5's running Neovide RPC socket (`$XDG_RUNTIME_DIR/nvim-notes.sock`), launching a new WS 5 instance if needed

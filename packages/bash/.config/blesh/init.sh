# ble.sh configuration: fish-like typeahead, Nord colors, vi-mode cursors.
# shellcheck shell=bash disable=SC2154

# Typeahead / auto-complete suggestions from history and completion
bleopt complete_auto_complete=1
bleopt complete_auto_delay=50
bleopt complete_auto_history=1
bleopt complete_ambiguous=1

# Vi mode cursors (beam in insert, block in normal); suppress mode badge line
blehook/eval-after-load keymap_vi 'bleopt keymap_vi_mode_show='
ble-bind -m vi_imap --cursor 5
ble-bind -m vi_nmap --cursor 2

# Quiet exit/elapsed/eol markers (starship already renders status and duration)
bleopt exec_errexit_mark=
bleopt exec_elapsed_mark=
bleopt prompt_eol_mark=

# Nord palette faces
ble-face auto_complete='fg=#616e88,italic'
ble-face syntax_default='fg=#d8dee9'
ble-face syntax_command='fg=#88c0d0'
ble-face syntax_function_name='fg=#8fbcbb'
ble-face syntax_error='fg=#bf616a'
ble-face syntax_quoted='fg=#a3be8c'
ble-face syntax_quotation='fg=#a3be8c'
ble-face syntax_escape='fg=#ebcb8b'
ble-face syntax_expr='fg=#b48ead'
ble-face syntax_comment='fg=#616e88'
ble-face syntax_varname='fg=#d8dee9'
ble-face syntax_delimiter='fg=#81a1c1'
ble-face syntax_param_expansion='fg=#b48ead'
ble-face syntax_history_expansion='fg=#ebcb8b'
ble-face syntax_tilde='fg=#8fbcbb'
ble-face syntax_document='fg=#a3be8c'
ble-face syntax_document_begin='fg=#81a1c1'
ble-face region='bg=#434c5e'
ble-face region_match='fg=#2e3440,bg=#88c0d0'
ble-face filename_directory='fg=#81a1c1,bold'
ble-face filename_directory_sticky='fg=#2e3440,bg=#a3be8c'
ble-face filename_executable='fg=#a3be8c'
ble-face filename_link='fg=#88c0d0'
ble-face filename_orphan='fg=#bf616a,underline'
ble-face command_alias='fg=#8fbcbb'
ble-face command_builtin='fg=#81a1c1'
ble-face command_file='fg=#a3be8c'
ble-face command_function='fg=#88c0d0'
ble-face command_keyword='fg=#81a1c1'

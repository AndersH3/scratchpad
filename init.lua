-- ~/.textadept/init.lua
-- Button-only clipboard scratchpad for Textadept

local function configure_buffer(buf)
  buf.multiple_selection = true
  buf.additional_selection_typing = true
  buf.eol_mode = buffer.EOL_LF -- match normalized '\n' line endings when typing
end

events.connect(events.BUFFER_NEW, function()
  configure_buffer(buffer)
end)

-- Remove menus/tabs/margins and configure the initial scratchpad buffer
events.connect(events.INITIALIZED, function()
  ui.menubar = {}
  ui.tabs = false
  view.wrap_mode = view.WRAP_WORD -- switch to view.WRAP_NONE for code
  for i = 1, view.margins do
    view.margin_width_n[i] = 0    -- hide line numbers, markers, and fold margins
  end
  configure_buffer(buffer)
end)

-- Skip "Save changes?" prompts when closing the window
events.connect(events.QUIT, function()
  for _, buf in ipairs(_BUFFERS) do
    buf:set_save_point()
  end
end, 1) -- index 1 runs ahead of Textadept's built-in quit check

-- Normalize line endings, remove spaces/tabs before newlines,
-- and trim leading and trailing spaces, tabs, and newlines
local function strip_whitespace(s)
  s = s:gsub('\r\n?', '\n')
  s = s:gsub('[ \t]+\n', '\n')
  -- s = s:gsub('\n[ \t]+', '\n') -- uncomment to also strip leading spaces/tabs per line
  s = s:gsub('^[ \t\n]+', '')
  return (s:gsub('[ \t\n]+$', ''))
end

-- Collect active non-empty selections in sorted, merged order (1-based positions)
local function get_merged_selections()
  local ranges = {}
  for i = 1, buffer.selections do
    local s = buffer.selection_n_start[i]
    local e = buffer.selection_n_end[i]
    if s > e then s, e = e, s end
    if s < e then ranges[#ranges + 1] = {s = s, e = e} end
  end
  table.sort(ranges, function(a, b) return a.s < b.s end)

  local merged = {}
  for _, r in ipairs(ranges) do
    local last = merged[#merged]
    if last and r.s <= last.e then
      if r.e > last.e then last.e = r.e end
    else
      merged[#merged + 1] = {s = r.s, e = r.e}
    end
  end
  return merged
end

local function delete_ranges(ranges)
  -- Delete back-to-front so earlier byte offsets do not shift
  for i = #ranges, 1, -1 do
    buffer:delete_range(ranges[i].s, ranges[i].e - ranges[i].s)
  end
end

local function copy()
  local ranges = get_merged_selections()
  if #ranges == 0 then return end
  local parts = {}
  for _, r in ipairs(ranges) do
    parts[#parts + 1] = buffer:text_range(r.s, r.e)
  end
  ui.clipboard_text = strip_whitespace(table.concat(parts)) -- use '\n' to separate chunks
end

local function cut()
  local ranges = get_merged_selections()
  if #ranges == 0 then return end
  copy()
  buffer:begin_undo_action()
  delete_ranges(ranges)
  buffer:set_empty_selection(ranges[1].s) -- collapse leftover extra carets
  buffer:end_undo_action()
end

local function paste()
  local data = ui.clipboard_text
  if not data or data == '' then return end
  data = strip_whitespace(data)
  if data == '' then return end
  local ranges = get_merged_selections()
  buffer:begin_undo_action()
  local insert_pos = #ranges > 0 and ranges[1].s or buffer.current_pos
  if #ranges > 0 then delete_ranges(ranges) end
  buffer:insert_text(insert_pos, data)
  buffer:set_empty_selection(insert_pos + #data)
  buffer:end_undo_action()
end

local function select_all()
  buffer:select_all()
end

local function invert_selection()
  buffer.multiple_selection = true
  local doc_end = buffer.length + 1
  local ranges = get_merged_selections()
  local inverted = {}
  local cursor = 1

  for _, r in ipairs(ranges) do
    if cursor < r.s then
      inverted[#inverted + 1] = {s = cursor, e = r.s}
    end
    cursor = r.e
  end
  if cursor < doc_end then
    inverted[#inverted + 1] = {s = cursor, e = doc_end}
  end

  if #inverted == 0 then
    buffer:set_empty_selection(1)
    return
  end
  -- Scintilla takes (caret, anchor) order
  buffer:set_selection(inverted[1].e, inverted[1].s)
  for i = 2, #inverted do
    buffer:add_selection(inverted[i].e, inverted[i].s)
  end
end

-- Entry point called by the 5 buttons in the GTK/Qt toolbar patch
local actions = {
  cut = cut,
  copy = copy,
  paste = paste,
  select_all = select_all,
  invert_selection = invert_selection,
}

function toolbar_action(name)
  local fn = actions[name]
  if fn then fn() end
end

-- Keep keyboard shortcuts aligned with the multi-range toolbar buttons
local mod = OSX and 'cmd+' or 'ctrl+'
keys[mod .. 'x'] = cut
keys[mod .. 'c'] = copy
keys[mod .. 'v'] = paste
keys[mod .. 'a'] = select_all

-- Swallow accidental file/tab shortcuts so dialogs never open
for _, k in ipairs({'o', 's', 'shift+s', 'n', 'w'}) do
  keys[mod .. k] = function() end
end

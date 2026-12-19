--[[
claude-log.lua — show the Claude logs as a searchable accordion.

A page that contains an empty  ::: {#claude-log} :::  div gets, in its place:
  * a search box that hides every entry that doesn't contain the typed text,
  * "Expand all" / "Collapse all" buttons,
  * one collapsible <details> per log entry, newest first.

Sources (read at render time, so the page always matches the files):
  * claude-log.md           ## Session N: DATE  /  ### entry   (Claude Code sessions)
  * t-newsletter-session.md ## entry                          (the first Claude.ai chat)
The chat came first, so it is listed last.
]]

local function project_dir()
  if quarto and quarto.project and quarto.project.directory then
    return quarto.project.directory
  end
  return "."
end

local function read_md(name)
  local f = io.open(project_dir() .. "/" .. name, "r")
  if not f then return nil end
  local text = f:read("a")
  f:close()
  -- The log quotes article syntax. Keep Quarto from acting on it here:
  -- "@tbl-x" must not become a crossref, and `{{< meta … >}}` must not run as a shortcode.
  -- Read as GitHub-flavored markdown: the logs are written for GitHub, where a list may
  -- start right after a "**Decisions:**" line with no blank line.
  return pandoc.read(text, "gfm").blocks:walk({
    Cite = function(c) return c.content end,
    Code = function(c)
      local esc = c.text:gsub("&", "&amp;"):gsub("<", "&lt;"):gsub(">", "&gt;"):gsub("{", "&#123;")
      return pandoc.RawInline("html", "<code>" .. esc .. "</code>")
    end,
  })
end

local function html(s) return pandoc.RawBlock("html", s) end

local function inline_html(inlines)
  local out = pandoc.write(pandoc.Pandoc({ pandoc.Plain(inlines) }), "html")
  return (out:gsub("%s+$", ""))
end

-- Headings inside an entry become bold paragraphs: they shouldn't land in the page TOC.
local function flatten(block)
  if block.t == "Header" then return pandoc.Para({ pandoc.Strong(block.content) }) end
  return block
end

-- Split blocks into groups (at group_level headers) of entries (at entry_level headers).
-- With group_level nil, every entry goes into one group titled `default_title`.
local function parse(blocks, group_level, entry_level, default_title)
  local groups, group, entry = {}, nil, nil
  if not group_level then
    group = { title = default_title, entries = {} }
    table.insert(groups, group)
  end
  for _, b in ipairs(blocks) do
    if group_level and b.t == "Header" and b.level == group_level then
      group = { title = pandoc.utils.stringify(b.content), entries = {} }
      table.insert(groups, group)
      entry = nil
    elseif group and b.t == "Header" and b.level == entry_level then
      entry = { title = b.content, body = {} }
      table.insert(group.entries, entry)
    elseif entry and b.t ~= "HorizontalRule" then
      table.insert(entry.body, flatten(b))
    end
  end
  return groups
end

local function reversed(t)
  local r = {}
  for i = #t, 1, -1 do table.insert(r, t[i]) end
  return r
end

local SCRIPT = [[
<script>
(function () {
  const root = document.getElementById("claude-log");
  if (!root) return;
  const input = root.querySelector(".clog-search");
  const count = root.querySelector(".clog-count");
  const entries = Array.from(root.querySelectorAll("details.clog-entry"));
  const groups = Array.from(root.querySelectorAll(".clog-group"));
  const total = entries.length;
  function setAll(open) {
    entries.forEach(d => { if (!d.hidden) d.open = open; });
  }
  function filter() {
    const q = input.value.trim().toLowerCase();
    let shown = 0;
    entries.forEach(d => {
      const hit = !q || d.textContent.toLowerCase().includes(q);
      d.hidden = !hit;
      if (hit) shown++;
      d.open = !!q && hit;
    });
    groups.forEach(g => {
      g.hidden = !g.querySelector("details.clog-entry:not([hidden])");
    });
    count.textContent = q ? shown + " of " + total + " entries match" : total + " entries";
  }
  root.querySelector(".clog-expand").addEventListener("click", () => setAll(true));
  root.querySelector(".clog-collapse").addEventListener("click", () => setAll(false));
  input.addEventListener("input", filter);
  filter();
})();
</script>
]]

local function build()
  local groups = {}
  local log = read_md("claude-log.md")
  if log then
    for _, g in ipairs(reversed(parse(log, 2, 3))) do table.insert(groups, g) end
  end
  local chat = read_md("t-newsletter-session.md")
  if chat then
    for _, g in ipairs(parse(chat, nil, 2, "Claude.ai chat: 2026-12-09 (planning the newsletter)")) do
      table.insert(groups, g)
    end
  end

  local out = {
    html([[
<div class="clog-controls">
  <input type="search" class="form-control clog-search" placeholder="Search the log…" aria-label="Search the log">
  <div class="clog-buttons">
    <button type="button" class="btn btn-sm btn-outline-secondary clog-expand">Expand all</button>
    <button type="button" class="btn btn-sm btn-outline-secondary clog-collapse">Collapse all</button>
    <span class="clog-count"></span>
  </div>
</div>]]),
  }
  for _, g in ipairs(groups) do
    local title = g.title:gsub("&", "&amp;"):gsub("<", "&lt;")
    table.insert(out, html('<div class="clog-group">\n<p class="clog-group-title">' .. title .. "</p>"))
    for _, e in ipairs(reversed(g.entries)) do
      table.insert(out, html('<details class="clog-entry">\n<summary>' .. inline_html(e.title) .. "</summary>"))
      table.insert(out, pandoc.Div(e.body, pandoc.Attr("", { "clog-body" })))
      table.insert(out, html("</details>"))
    end
    table.insert(out, html("</div>"))
  end
  table.insert(out, html(SCRIPT))
  return out
end

function Div(div)
  if div.identifier ~= "claude-log" then return nil end
  if not quarto.doc.is_format("html") then return {} end
  div.content = build()
  return div
end

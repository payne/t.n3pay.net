--[[
article-meta.lua — make every article easy to cite and find again.

For any document with `article-id` in its front matter this filter:
  * puts a "cite this" box at the top (HTML and PDF), showing the ID,
    the permalink, the editions that include the article, and its status;
  * stamps every PDF page footer with the ID and permalink, so a single
    printed page still tells you where it came from.

Edition membership is read from editions/edition-*.json, so the JSON files
stay the single source of truth.
]]

-- The site's name and address come from the pub: block of the Quarto profile
-- (_quarto-n3pay.yml, _quarto-ojug.yml), so one source builds both sites.
local PUB = { name = "t.N3PAY.net", host = "t.n3pay.net", url = "https://t.n3pay.net" }

local function str(x)
  if x == nil then return nil end
  return pandoc.utils.stringify(x)
end

local function project_dir()
  if quarto and quarto.project and quarto.project.directory then
    return quarto.project.directory
  end
  return "."
end

local function decode_json(text)
  if pandoc.json and pandoc.json.decode then
    return pandoc.json.decode(text, false)
  end
  return quarto.json.decode(text)
end

-- Returns a sorted list of edition numbers that list `id`.
local function editions_containing(id)
  local dir = pandoc.path.join({ project_dir(), "editions" })
  local ok, files = pcall(pandoc.system.list_directory, dir)
  if not ok then return {} end
  local found = {}
  for _, f in ipairs(files) do
    local n = f:match("^edition%-(%d+)%.json$")
    if n then
      local fh = io.open(pandoc.path.join({ dir, f }), "r")
      if fh then
        local ok2, data = pcall(decode_json, fh:read("a"))
        fh:close()
        if ok2 and type(data) == "table" and type(data.articles) == "table" then
          for _, a in ipairs(data.articles) do
            if a == id then table.insert(found, tonumber(n)) end
          end
        end
      end
    end
  end
  table.sort(found)
  return found
end

local function authors_text(meta)
  local a = meta.author
  if a == nil then return PUB.name end
  if pandoc.utils.type(a) == "List" then
    local names = {}
    for _, v in ipairs(a) do
      if type(v) == "table" and v.name then
        table.insert(names, str(v.name))
      else
        table.insert(names, str(v))
      end
    end
    return table.concat(names, "; ")
  end
  if type(a) == "table" and a.name then return str(a.name) end
  return str(a)
end

local function typst_escape(s)
  return (s:gsub("([#%[%]%*_`$@<>\\])", "\\%1"))
end

function Pandoc(doc)
  local meta = doc.meta
  if meta.pub then
    for _, k in ipairs({ "name", "host", "url" }) do
      if meta.pub[k] then PUB[k] = str(meta.pub[k]) end
    end
  end
  local id = str(meta["article-id"])
  if not id or id == "" then return nil end

  local url = PUB.url .. "/a/" .. id .. "/"
  local eds = editions_containing(id)
  local ed_text = "not yet in an edition"
  if #eds > 0 then
    local parts = {}
    for _, n in ipairs(eds) do table.insert(parts, "Edition " .. n) end
    ed_text = table.concat(parts, ", ")
  end
  local status = str(meta["status"]) or "published"
  local year = (str(meta.date) or ""):match("%d%d%d%d") or ""
  local title = str(meta.title) or id
  local cite = string.format('%s (%s). "%s." %s, article %s. %s',
    authors_text(meta), year, title, PUB.name, id, url)

  -- The cite box (both formats).
  local lines = {
    pandoc.Strong({ pandoc.Str("Article " .. id) }),
    pandoc.Str(" · "),
    pandoc.Link(url, url),
    pandoc.Str(" · " .. ed_text),
  }
  if status ~= "published" then
    table.insert(lines, pandoc.Str(" · "))
    table.insert(lines, pandoc.Span({ pandoc.Str(status) }, { class = "status-draft" }))
  end
  local box = pandoc.Div({
    pandoc.Para(lines),
    pandoc.Para({ pandoc.Emph({ pandoc.Str("Cite as: ") }), pandoc.Str(cite) }),
  }, { class = "cite-box" })
  table.insert(doc.blocks, 1, box)

  -- Drafts are public for reviewers but kept out of search engines until published.
  -- (_site/_headers, written by tools/editions.py, does the same for the PDFs.)
  if status ~= "published" and quarto and quarto.doc.is_format("html") then
    quarto.doc.include_text("in-header", '<meta name="robots" content="noindex">')
  end

  -- PDF footer on every page.
  if quarto and quarto.doc.is_format("typst") then
    local footer = string.format([[
#set page(footer: context [
  #set text(size: 7.5pt, fill: luma(90))
  %s · *%s* · #link("%s")[%s/a/%s/]
  #h(1fr)
  %s · page #counter(page).display("1 of 1", both: true)
])
]], typst_escape(PUB.name), id, url, PUB.host, id, typst_escape(status ~= "published" and status:upper() or ed_text))
    quarto.doc.include_text("in-header", footer)
  end

  return doc
end

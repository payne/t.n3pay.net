-- {{< git-stamp >}}: date and time of the last commit, in Omaha's time zone (America/Chicago),
-- and its short hash, linked to the commit on GitHub (the repository of git remote "origin").
-- Shortcodes don't see the website: block, so website.repo-url can't be used here.
-- The values come from git at render time, so a build shows the commit it was built from.

local function run(cmd)
  local p = io.popen(cmd .. " 2>/dev/null")
  if not p then return nil end
  local out = p:read("*a")
  p:close()
  out = out and out:gsub("%s+$", "") or ""
  return out ~= "" and out or nil
end

return {
  ["git-stamp"] = function(args, kwargs, meta)
    local line = run("TZ=America/Chicago git log -1 --date=format-local:'%Y-%m-%d %H:%M %Z' --format='%h|%H|%cd'")
    if not line then
      return pandoc.Emph(pandoc.Str("(commit information unavailable)"))
    end
    local short, full, when = line:match("^([^|]+)|([^|]+)|(.+)$")
    local repo = run("git remote get-url origin")
    if repo then
      repo = repo:gsub("^git@github%.com:", "https://github.com/"):gsub("%.git$", "")
      if not repo:match("^https://github%.com/") then repo = nil end
    end
    local hash = pandoc.Code(short)
    local hash_inline = repo and pandoc.Link({ hash }, repo .. "/commit/" .. full) or hash
    return pandoc.Inlines({
      pandoc.Str("Last commit:"), pandoc.Space(), hash_inline, pandoc.Space(),
      pandoc.Str("on"), pandoc.Space(), pandoc.Str(when), pandoc.Str("."),
    })
  end,
}

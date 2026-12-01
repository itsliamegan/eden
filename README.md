# Eden

Eden is a static site generator. It builds sites from static content, templates,
and configuration. It is designed for small, personal websites or documentation
sites. It is in the lineage of Jekyll, Hugo, and Zola.

The [manual](docs/manual.md) describes the content model as well as how to
create, configure, and build a site.

## Installation

Eden requires [uv](https://docs.astral.sh/uv/), Git, and
[Node.js](https://nodejs.org/) with npm. Install it as a uv tool:

```sh
uv tool install git+https://github.com/itsliamegan/eden
```

Run `uv tool upgrade eden` to update it.

Each site installs its own copy of esbuild with npm.

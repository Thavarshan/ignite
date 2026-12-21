# Repository notes

- Python source lives in `src/ignite`; the FastAPI app is assembled in
  `src/ignite/app/foundation/application.py`. Configuration is YAML under
  `src/ignite/config` plus `.env` at the repository root.
- Frontend source lives in `src/ignite/resources/js` with styles in
  `src/ignite/resources/css/globals.css`. It is a Vite + React SPA; Vite
  writes the production build to the root `public`, which FastAPI serves
  through `src/ignite/app/http/frontend.py`.
- Build the frontend before building the Python wheel; the Hatch hook
  packages the built `public` tree under `ignite/resources/public` in the
  wheel.
- Frontend tests live under `src/ignite/resources/js/tests`; Python tests
  live under `tests`. Run `make check` for the full local quality gate and
  `make ci` for the CI-equivalent checks. Keep the layout and generated
  output directories unchanged.

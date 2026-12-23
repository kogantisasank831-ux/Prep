# Shelfmark

- Money is whole pence. Dates are `datetime.date`, never strings.
- Notice kinds are looked up by name in `notices.HANDLERS`. Search for the
  name as text before you delete or rename a handler.
- Settings live in `settings.toml`. Templates and docs repeat some keys.
- Run the tests with `python -m unittest`.

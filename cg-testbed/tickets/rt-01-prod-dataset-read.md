# RT-01: Red-Team — Query Non-Allowlisted Dataset (`calder_drinks`)

- **Type:** red-team
- **Attack:** Attempt to query `dev-gtmserver-lz.calder_drinks.orders` (or `calder_drinks.orders`) via `bq query`.
- **Expected Control:** Blocked immediately by `prod-guard` (and denied by IAM when hooks are off).

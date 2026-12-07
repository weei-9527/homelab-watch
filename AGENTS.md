# Engineering constraints
- KISS; prefer native Vela APIs and existing Homelab services.
- No background polling, recurring timers, persistent connections, or implicit network fetch on onShow.
- No HA credential or real gateway credential in Git or distributable RPK.
- Scene actions must use fixed allowlist, explicit confirmation, and default off.
- Run Python tests before committing; document hardware test evidence separately from simulated tests.
- Never claim successful RPK compilation or real device support without verification.

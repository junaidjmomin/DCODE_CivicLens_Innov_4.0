# CivicLens Expo Client

React Native/Expo reporting prototype, installed by the root npm workspaces.
From the root run `npm run mobile:start` after the root dependency install.
`EXPO_PUBLIC_API_URL` is read by `src/services/api.ts`; its fallback is
`http://localhost:8000/api/v1`. Use an API address reachable from the emulator or
device, not a historical private LAN address. No native build or EAS cloud build
was verified during this cleanup. See [setup](../docs/local-setup.md) and
[limitations](../docs/limitations.md); simulated references are not immutable proof.

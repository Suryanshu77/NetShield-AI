# Known Limitations

- Live packet capture requires administrator privileges and Npcap/libpcap; not validated in all environments.
- ML evaluation uses synthetic data; real dataset performance may differ.
- Attack classification minority-class performance is weak.
- WebSocket token passed via query string.
- Frontend API URL defaults to localhost; configure `VITE_API_BASE_URL` for other hosts.
- No automated browser/UI tests.
- No notification delivery (email/SMS) implemented.

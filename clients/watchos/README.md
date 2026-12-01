# FinOS for Apple Watch

A SwiftUI watchOS client for the FinOS companion API. It shows today's spend,
habit streaks and upcoming reminders, and sends dictated text to
`POST /companion/message`, so you can say things like:

- "Remind me to pay the credit card bill tomorrow at 9am"
- "Spent 320 on Uber"
- "Did gym"
- "Can I afford a ₹60,000 phone this month?" (answered by the multi-agent graph)

## Setup

1. In Xcode 15+, create a new **watchOS → App** project named `FinOSWatch` (SwiftUI, watch-only).
2. Delete the generated `ContentView.swift` / `FinOSWatchApp.swift` and add every file in `FinOSWatch/`.
3. Run the FinOS backend somewhere the watch can reach (same Wi-Fi or a tunnel such as Tailscale).
   For a plain-HTTP dev server, add an `NSAppTransportSecurity → NSAllowsLocalNetworking = YES` entry to the target's Info.
4. Sign in to the web app and mint a device token:
   ```bash
   curl -X POST http://<host>:8000/auth/device-token \
        -H "Authorization: Bearer <session token>" \
        -H "Content-Type: application/json" \
        -d '{"device_name": "apple-watch", "days_valid": 90}'
   ```
5. On the watch, open **Settings** and enter the server URL and token. The token is stored in the Keychain.

Requires watchOS 10+.

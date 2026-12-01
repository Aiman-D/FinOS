import SwiftUI

@main
struct FinOSWatchApp: App {
    @StateObject private var api = FinOSAPI()

    var body: some Scene {
        WindowGroup {
            NavigationStack {
                ContentView()
            }
            .environmentObject(api)
        }
    }
}

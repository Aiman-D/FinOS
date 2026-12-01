import SwiftUI

struct ContentView: View {
    @EnvironmentObject private var api: FinOSAPI
    @State private var draft = ""

    var body: some View {
        List {
            if !api.isConfigured {
                NavigationLink("Set up FinOS") { SettingsView() }
            } else {
                Section {
                    // On watchOS, tapping a TextField offers dictation, scribble and keyboard.
                    TextField("Ask or log…", text: $draft)
                        .onSubmit {
                            let text = draft
                            draft = ""
                            Task { await api.send(text) }
                        }
                    if api.isBusy { ProgressView() }
                    if let reply = api.lastReply {
                        Text(reply).font(.footnote)
                    }
                    if let error = api.error {
                        Text(error).font(.footnote).foregroundStyle(.red)
                    }
                }

                if let s = api.summary {
                    Section("Spend") {
                        LabeledContent("Today", value: s.spentToday, format: .currency(code: "INR").precision(.fractionLength(0)))
                        LabeledContent("Month", value: s.spentThisMonth, format: .currency(code: "INR").precision(.fractionLength(0)))
                    }

                    if !s.habits.isEmpty {
                        Section("Habits") {
                            ForEach(s.habits) { habit in
                                Button {
                                    Task { await api.logHabit(habit.name) }
                                } label: {
                                    HStack {
                                        Image(systemName: habit.doneToday ? "checkmark.circle.fill" : "circle")
                                        Text(habit.name.capitalized)
                                        Spacer()
                                        Text("\(habit.streak)d").foregroundStyle(.secondary)
                                    }
                                }
                                .disabled(habit.doneToday)
                            }
                        }
                    }

                    if !s.upcomingReminders.isEmpty {
                        Section("Reminders") {
                            ForEach(s.upcomingReminders) { r in
                                VStack(alignment: .leading) {
                                    Text(r.text)
                                    Text(r.dueAt, format: .dateTime.weekday().hour().minute())
                                        .font(.caption2).foregroundStyle(.secondary)
                                }
                            }
                        }
                    }
                }

                NavigationLink("Settings") { SettingsView() }
            }
        }
        .navigationTitle("FinOS")
        .task { if api.isConfigured { await api.refresh() } }
        .refreshable { await api.refresh() }
    }
}

struct SettingsView: View {
    @EnvironmentObject private var api: FinOSAPI
    @State private var token = ""

    var body: some View {
        Form {
            TextField("Server URL", text: $api.baseURL)
                .textContentType(.URL)
            SecureField("Device token", text: $token)
            Button("Save") {
                if !token.isEmpty { api.token = token }
                Task { await api.refresh() }
            }
            Text("Mint a token with POST /auth/device-token while signed in to the web app.")
                .font(.caption2).foregroundStyle(.secondary)
        }
        .navigationTitle("Settings")
    }
}

import Foundation

struct MessageRequest: Encodable {
    let text: String
    let source = "watch"
}

struct MessageResponse: Decodable {
    let intent: String
    let reply: String
    let id: Int?
}

struct ReminderItem: Decodable, Identifiable {
    let id: Int
    let text: String
    let dueAt: Date

    enum CodingKeys: String, CodingKey { case id, text, dueAt = "due_at" }
}

struct HabitItem: Decodable, Identifiable {
    let id: Int
    let name: String
    let streak: Int
    let doneToday: Bool

    enum CodingKeys: String, CodingKey { case id, name, streak, doneToday = "done_today" }
}

struct DailySummary: Decodable {
    let date: String
    let spentToday: Double
    let spentThisMonth: Double
    let upcomingReminders: [ReminderItem]
    let habits: [HabitItem]

    enum CodingKeys: String, CodingKey {
        case date, habits
        case spentToday = "spent_today"
        case spentThisMonth = "spent_this_month"
        case upcomingReminders = "upcoming_reminders"
    }
}

struct HabitLogResponse: Decodable {
    let id: Int
    let name: String
    let streak: Int
}

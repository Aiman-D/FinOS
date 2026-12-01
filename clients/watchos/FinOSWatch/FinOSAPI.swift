import Foundation

/// Client for the FinOS companion REST API (`/companion/*`).
/// The base URL is stored in UserDefaults and the device token in the Keychain.
@MainActor
final class FinOSAPI: ObservableObject {
    @Published var summary: DailySummary?
    @Published var lastReply: String?
    @Published var error: String?
    @Published var isBusy = false

    @Published var baseURL: String {
        didSet { UserDefaults.standard.set(baseURL, forKey: "finos.baseURL") }
    }
    var token: String {
        get { Keychain.read("finos.token") ?? "" }
        set { Keychain.write("finos.token", value: newValue); objectWillChange.send() }
    }
    var isConfigured: Bool { !baseURL.isEmpty && !token.isEmpty }

    private let decoder: JSONDecoder = {
        let d = JSONDecoder()
        d.dateDecodingStrategy = .custom { decoder in
            let raw = try decoder.singleValueContainer().decode(String.self)
            let f = ISO8601DateFormatter()
            f.formatOptions = [.withInternetDateTime, .withFractionalSeconds]
            if let date = f.date(from: raw) { return date }
            f.formatOptions = [.withInternetDateTime]
            if let date = f.date(from: raw) { return date }
            throw DecodingError.dataCorrupted(.init(codingPath: decoder.codingPath, debugDescription: "Bad date \(raw)"))
        }
        return d
    }()

    init() {
        baseURL = UserDefaults.standard.string(forKey: "finos.baseURL") ?? ""
    }

    // MARK: - Endpoints

    func refresh() async {
        await run { self.summary = try await self.get("/companion/summary") }
    }

    /// Send dictated text: reminders, expenses, habits or a question for the agents.
    func send(_ text: String) async {
        let trimmed = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { return }
        await run {
            let res: MessageResponse = try await self.post("/companion/message", body: MessageRequest(text: trimmed))
            self.lastReply = res.reply
            self.summary = try await self.get("/companion/summary")
        }
    }

    func logHabit(_ name: String) async {
        let path = "/companion/habits/\(name.addingPercentEncoding(withAllowedCharacters: .urlPathAllowed) ?? name)/log"
        await run {
            let _: HabitLogResponse = try await self.post(path, body: Optional<String>.none)
            self.summary = try await self.get("/companion/summary")
        }
    }

    // MARK: - Plumbing

    private func run(_ work: @escaping () async throws -> Void) async {
        isBusy = true
        error = nil
        defer { isBusy = false }
        do { try await work() } catch { self.error = Self.describe(error) }
    }

    private func request(_ path: String, method: String) throws -> URLRequest {
        guard let url = URL(string: baseURL.trimmingCharacters(in: CharacterSet(charactersIn: "/")) + path) else {
            throw APIError.badURL
        }
        var req = URLRequest(url: url, timeoutInterval: 120)
        req.httpMethod = method
        req.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
        req.setValue("application/json", forHTTPHeaderField: "Content-Type")
        return req
    }

    private func get<T: Decodable>(_ path: String) async throws -> T {
        try await perform(request(path, method: "GET"))
    }

    private func post<T: Decodable, B: Encodable>(_ path: String, body: B?) async throws -> T {
        var req = try request(path, method: "POST")
        if let body { req.httpBody = try JSONEncoder().encode(body) }
        return try await perform(req)
    }

    private func perform<T: Decodable>(_ req: URLRequest) async throws -> T {
        let (data, response) = try await URLSession.shared.data(for: req)
        guard let http = response as? HTTPURLResponse else { throw APIError.noResponse }
        guard (200..<300).contains(http.statusCode) else { throw APIError.status(http.statusCode) }
        return try decoder.decode(T.self, from: data)
    }

    private static func describe(_ error: Error) -> String {
        switch error {
        case APIError.status(401): return "Token expired. Update it in Settings."
        case APIError.status(let code): return "Server error \(code)"
        case APIError.badURL: return "Check the server URL in Settings."
        default: return error.localizedDescription
        }
    }
}

enum APIError: Error {
    case badURL, noResponse, status(Int)
}

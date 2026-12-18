import SwiftUI

extension ProPlan {
    static let app = ProPlan(
        name: "Hamurapi Pro", base: "com.nulljosh.hamurabi.pro", firstVersion: "1.1.0", firstBuild: "202612182000",
        symbol: "crown.fill",
        points: [("Play the daily game of any of the last 60 days", "calendar"),
                 ("A book of every reign you finish", "book.closed")],
        alwaysFree: "The story, the classic 1968 game, today's game and every difficulty stay free.",
        privacy: URL(string: "https://hamurapi.jaybulb.com/privacy")!)
}

/// One finished reign, as the book keeps it. Written for everyone, so the book is already full on the day you get Pro.
struct Reign: Codable, Identifiable {
    var id = UUID()
    let ended: Date
    let mode: GameModel.Mode
    let day: Int
    let grade: String
    let people: Int, acres: Int, starved: Int

    static func load(_ defaults: UserDefaults) -> [Reign] {
        defaults.data(forKey: "book").flatMap { try? JSONDecoder().decode([Reign].self, from: $0) } ?? []
    }

    static func add(_ reign: Reign, to defaults: UserDefaults) {
        if let data = try? JSONEncoder().encode(([reign] + load(defaults)).prefix(500).map { $0 }) { defaults.set(data, forKey: "book") }
    }

    var name: String {
        switch mode {
        case .story: return "Story"
        case .classic: return "Classic 1968"
        case .daily: return "Daily game"
        case .past: return "Game of \(Self.date(day))"
        }
    }

    /// A game's day is counted in UTC, so it is written in UTC too.
    static func date(_ day: Int) -> String {
        var style = Date.FormatStyle(date: .abbreviated, time: .omitted)
        style.timeZone = .gmt
        return Date(timeIntervalSince1970: Double(day) * 86400).formatted(style)
    }
}

/// In settings: past games, the reign book, and Get Pro.
struct ProSection: View {
    let game: GameModel
    let close: () -> Void
    @ObservedObject private var pro = ProStore.shared
    @State private var page: Page?
    enum Page: String, Identifiable { case past, book; var id: String { rawValue } }

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text("Hamurapi Pro").font(.subheadline.weight(.bold))
            open("Past games", "calendar", .past)
            open("Reign book", "book.closed", .book)
            if ProStore.canSell {
                ProRow().buttonStyle(.plain).foregroundStyle(Theme.accent).font(.headline)
                ProFooter().font(.caption).foregroundStyle(Theme.muted).fixedSize(horizontal: false, vertical: true)
            }
        }
        .proPlans($pro.showingPlans)
        .sheet(item: $page) { page in
            switch page {
            case .past: PastGames { day in self.page = nil; close(); game.begin(past: day) }
            case .book: ReignBook(reigns: game.book)
            }
        }
    }

    private func open(_ title: String, _ symbol: String, _ to: Page) -> some View {
        Button { Task { if await pro.allows() { page = to } } } label: {
            HStack { Label(title, systemImage: symbol); Spacer(); Image(systemName: pro.isPro ? "chevron.right" : "lock").foregroundStyle(Theme.muted) }
                .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
    }
}

struct PastGames: View {
    let play: (Int) -> Void
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            List(1...60, id: \.self) { ago in
                Button(Reign.date(GameModel.today - ago)) { play(GameModel.today - ago) }
            }
            .navigationTitle("Past games")
            .toolbar { ToolbarItem(placement: .cancellationAction) { Button("Back") { dismiss() } } }
        }
        #if os(macOS)
        .frame(width: 420, height: 560)
        #endif
    }
}

struct ReignBook: View {
    let reigns: [Reign]
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        NavigationStack {
            List(reigns) { r in
                HStack {
                    Text(r.grade).font(.title3.weight(.bold)).foregroundStyle(Theme.accent).frame(width: 44, alignment: .leading)
                    VStack(alignment: .leading, spacing: 2) {
                        Text(r.name).font(.headline)
                        Text("\(fmt(r.people)) people, \(fmt(r.acres)) acres, \(fmt(r.starved)) starved").font(.footnote).foregroundStyle(.secondary)
                    }
                    Spacer()
                    Text(r.ended, format: .dateTime.month().day()).font(.footnote).foregroundStyle(.secondary)
                }
                .accessibilityElement(children: .combine)
            }
            .overlay { if reigns.isEmpty { ContentUnavailableView("No reigns yet", systemImage: "book.closed", description: Text("Finish a game and it goes in the book.")) } }
            .navigationTitle("Reign book")
            .toolbar { ToolbarItem(placement: .cancellationAction) { Button("Back") { dismiss() } } }
        }
        #if os(macOS)
        .frame(width: 460, height: 560)
        #endif
    }
}

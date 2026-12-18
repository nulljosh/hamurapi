import XCTest
@testable import Hamurapi

final class ProTests: XCTestCase {
    /// A past game uses that day's dice, goes in the book, and leaves today's game alone.
    func testPastGame() {
        let name = "hamurapi-pro-tests", defaults = UserDefaults(suiteName: name)!
        defaults.removePersistentDomain(forName: name)
        defer { defaults.removePersistentDomain(forName: name) }
        var dice = SplitMix(x: 20_000), city = City()
        while city.over.isEmpty { _ = step(&city, city.sensibleOrders, &dice) }

        let game = GameModel(defaults: defaults)
        game.begin(past: 20_000)
        while game.phase != .over {
            if game.phase == .orders { game.submit() } else { game.next() }
        }
        XCTAssertEqual(game.city.grain, city.grain)
        XCTAssertEqual(game.city.people, city.people)
        XCTAssertFalse(game.playedToday)
        XCTAssertEqual(game.dailyGrade, "")
        XCTAssertEqual(game.book.count, 1)
        XCTAssertEqual(game.book.first?.day, 20_000)
        XCTAssertEqual(game.book.first?.mode, .past)
    }
}

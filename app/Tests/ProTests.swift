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

    // MARK: colours

    /// Words stay readable in light and in dark: WCAG contrast of 4.5 or more, on the page and on the main button.
    func testBothThemesAreReadable() {
        func luminance(_ c: [Double]) -> Double {
            let l = c.map { $0 <= 0.04045 ? $0 / 12.92 : pow(($0 + 0.055) / 1.055, 2.4) }
            return 0.2126 * l[0] + 0.7152 * l[1] + 0.0722 * l[2]
        }
        func contrast(_ a: [Double], _ b: [Double]) -> Double {
            let x = luminance(a), y = luminance(b)
            return (max(x, y) + 0.05) / (min(x, y) + 0.05)
        }
        for (name, pair) in [("ink", Theme.inkPair), ("muted", Theme.mutedPair), ("accent", Theme.accentPair)] {
            XCTAssertGreaterThanOrEqual(contrast(pair.light, Theme.skyPair.light), 4.5, "\(name) in light")
            XCTAssertGreaterThanOrEqual(contrast(pair.dark, Theme.skyPair.dark), 4.5, "\(name) in dark")
        }
        XCTAssertGreaterThanOrEqual(contrast([1, 1, 1], Theme.buttonPair.light), 4.5, "button in light")
        XCTAssertGreaterThanOrEqual(contrast([1, 1, 1], Theme.buttonPair.dark), 4.5, "button in dark")
        XCTAssertLessThan(luminance(Theme.skyPair.dark), 0.05, "dark has to be dark")
    }
}

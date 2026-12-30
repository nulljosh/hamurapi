import SwiftUI

private let gold = Color(red: 0.93, green: 0.73, blue: 0.29)

/// The ten years on the wrist: the same rules and dice as the iPhone game.
struct Reign: View {
    @State private var city = City()
    @State private var orders = City().sensibleOrders
    @State private var rng = SplitMix(x: UInt64.random(in: .min ... .max))
    @State private var report: YearReport?
    @AppStorage("watchBest") private var best = ""

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(alignment: .leading, spacing: 8) {
                    if let report { news(report) } else { court }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
            }
            .navigationTitle(city.over.isEmpty || report != nil ? "Year \(report?.year ?? city.year)" : "Reign over")
        }
    }

    private var court: some View {
        Group {
            if city.over.isEmpty {
                fact("People", city.people)
                fact("Grain", city.grain)
                fact("Acres", city.acres)
                fact("Land costs", city.price)
                amount("Buy land", $orders.buy, step: 10, from: city.minBuy, to: city.maxBuy)
                amount("Feed", $orders.feed, step: 100, from: 0, to: city.maxFeed(orders))
                amount("Plant", $orders.plant, step: 50, from: 0, to: city.maxPlant(orders))
                Button("Rule the year") { rule() }.tint(gold).disabled(!check(city, orders).isEmpty)
            } else {
                Text("Grade \(grade(city).rawValue)").font(.title2.bold()).foregroundStyle(gold)
                Text(city.over)
                if !best.isEmpty { Text("Best \(best)").foregroundStyle(.secondary) }
                Button("New reign") { restart() }.tint(gold)
            }
        }
    }

    private func news(_ r: YearReport) -> some View {
        Group {
            fact("Harvest", r.harvest)
            fact("Rats ate", r.rats)
            fact("Starved", r.starved)
            fact("Born", r.born)
            if r.plague { Text("Plague took half the city.").foregroundStyle(.red) }
            Button("Continue") { report = nil }.tint(gold)
        }
    }

    private func fact(_ name: String, _ value: Int) -> some View {
        HStack {
            Text(name).foregroundStyle(.secondary)
            Spacer()
            Text("\(value)").monospacedDigit()
        }
    }

    private func amount(_ name: String, _ value: Binding<Int>, step: Int, from low: Int, to high: Int) -> some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(name).font(.caption).foregroundStyle(gold)
            HStack {
                Button { value.wrappedValue = max(low, value.wrappedValue - step); trim() } label: { Image(systemName: "minus") }
                    .accessibilityLabel("Less: \(name)")
                Text("\(value.wrappedValue)").monospacedDigit().frame(maxWidth: .infinity)
                Button { value.wrappedValue = min(high, value.wrappedValue + step); trim() } label: { Image(systemName: "plus") }
                    .accessibilityLabel("More: \(name)")
            }
            .buttonStyle(.bordered)
        }
    }

    /// Each order's limit depends on the ones before it.
    private func trim() {
        orders.buy = min(max(orders.buy, city.minBuy), city.maxBuy)
        orders.feed = min(orders.feed, city.maxFeed(orders))
        orders.plant = min(orders.plant, city.maxPlant(orders))
    }

    private func rule() {
        report = step(&city, orders, &rng)
        orders = city.sensibleOrders
        if !city.over.isEmpty {
            let mark = grade(city)
            if Grade(rawValue: best).map({ mark > $0 }) ?? true { best = mark.rawValue }
        }
    }

    private func restart() {
        city = City()
        orders = city.sensibleOrders
        report = nil
    }
}

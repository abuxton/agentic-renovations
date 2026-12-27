# Energy and heating

Insulation, windows, heating, solar and stoves: what to decide, what to ask, and which claims to test. For grants and VAT see [costs.md](costs.md#grants). For consents see [approvals.md](approvals.md).

> Checked 26 December 2026. Savings and paybacks quoted by websites depend on the energy price on the day they were written. Where one matters to your decision, work it out again with [your own figures](#compare-running-costs).

## The order that works

1. **Repair and dry out.** Fix leaks, gutters and damp first.
2. **Reduce heat loss,** with ventilation planned at the same time.
3. **Size the heating** from a room-by-room heat-loss calculation of the improved house.
4. **Then add solar and a battery.**

Do disruptive parts while the house is already open. Floor insulation, underfloor heating and larger pipes are cheap to add during a renovation and expensive afterwards.

## Insulation

| Where | Know before you buy |
|---|---|
| Loft | 270 mm of mineral wool is the usual target. Filling an empty loft saves far more than topping up: Which? gives £190 a year for a semi from nothing, but only £13–£35 across house types from 120 mm (July 2026 prices). Keep eaves ventilation clear |
| Cavity wall | Needs a cavity of about 50 mm or more, in sound condition. Have it surveyed, especially on exposed sites |
| Solid wall | Inside loses floor area and needs careful moisture design. Outside changes the appearance and may need planning permission |
| Floor | Easiest while floors are up. Don't block airbricks under a timber floor |

**Ask the installer:** what survey was done, how moisture and ventilation are handled, which guarantee applies and whether it is insurance-backed.

## Windows and doors

- **Repair or replace?** Misted double glazing usually needs a new sealed unit, not a new frame. Which? puts the life of a unit at about 20 years.
- **Energy standard.** An [independent comparison](https://currentedition.co.uk/page-u-values) of the rules gives these for replacement windows. Confirm with building control or your registered installer:

| England | Wales | Scotland | Northern Ireland |
|---|---|---|---|
| U-value 1.4, or energy rating B | U-value 1.4, or energy rating B | U-value 1.4 (rating B in some cases) | U-value 1.6, or energy rating C |

- **Ventilation (England).** If the old windows had trickle vents, the new ones need vents at least as large. If they had none, ventilation must be no worse than before, and adding vents is the usual answer: LABC gives 8,000 mm² for habitable rooms and kitchens and 4,000 mm² for bathrooms. A night latch or a signed disclaimer is not a substitute.
- **Safety and escape.** Check low glazing, and [bedroom escape windows](rooms.md#bedrooms-and-nurseries).
- **Buying.** Get three like-for-like quotes. Ignore "today only" discounts. Several national brands share an owner, so three quotes may not be three competitors.

## Heating

| System | Suits | Check |
|---|---|---|
| Gas boiler | Homes on mains gas not ready to change | Size, controls, system cleaning, where the flue goes |
| Air source heat pump | Most homes after a heat-loss survey, best with low water temperatures | Outdoor position, cylinder space, radiator sizes, noise, electricity supply |
| Ground source heat pump | Plots with room for trenches or a borehole | Ground survey, much higher installation cost |
| Storage heaters | Flats or homes without gas, on a night-rate tariff | Tariff first, then heaters. Electricity costs about three times as much as gas per unit |
| Direct electric | Rarely used rooms | Cheap to fit, dear to run |

**Boiler rules, England only.** A new gas boiler must have a 92% energy label, with a timer and room thermostat. A combi also needs one of: weather compensation, load compensation, flue gas heat recovery, or smart controls that learn and optimise.

**Heat pump questions**
- Can I see the room-by-room heat-loss calculation, and the water temperature it is designed for?
- What seasonal efficiency do you expect, and what do your recent customers measure?
- Which radiators and pipes change? Where does the cylinder go?
- Are you MCS certified, and will you apply for the grant? The Boiler Upgrade Scheme gives £7,500 in England and Wales.
- Who tells the electricity network operator?

**Heat pump planning, England.** Often permitted development if it meets the MCS noise standard, the outdoor unit is 1.5 m³ or less on a house, and it is the only one (two are allowed on a detached house). It can't go on a pitched roof or within the grounds of a listed building, and conservation areas have extra limits. Check the [Planning Portal](https://www.planningportal.co.uk/info/200130/common_projects/27/heat_pumps/2) for the full list.

### Compare running costs

```bash
uv run reno running-costs --gas-used 11500                      # yearly gas use, from your bills
uv run reno running-costs --heat 9000 --gas 9.5 --electricity 24  # heat needed, and your own rates in pence
```

The default rates are the energy price cap for January to March 2027: electricity 32.69p and gas 10.96p per kWh. At those rates a home using 11,500 kWh of gas a year spends about £1,260 on it. A heat pump supplying the same heat costs about £1,065, within a range of about £820 to £1,280 depending on how efficiently it runs. Direct electric heating costs about £3,195.

- A heat pump breaks even with a typical boiler at an efficiency of about 2.5. A badly designed system can fall below that, so design matters more than brand.
- These are winter-quarter rates applied to a whole year. Gas rose sharply this quarter, and electricity carries no VAT until 31 March 2027, so run it again when prices change.
- Which? running costs, savings and paybacks were written at lower prices.

### Underfloor heating

| | Electric | Water |
|---|---|---|
| Best for | One small room, such as a bathroom | Extensions and whole floors |
| Floor build-up | Thin wire or mat, plus insulation board | Which? quotes about 130 mm. Low-profile systems are thinner |
| Running cost | High | Low, and suits a heat pump because it runs at about 35°C |
| Decide | Before tiling | Before floor levels, doors and stairs are fixed |

Tile and stone work best. Check the maximum temperature for wood and the thickness limit for carpet. Allow for warm-up of an hour or more. Photograph and measure the pipe or cable layout before it is covered, and get the test results.

## Solar panels and batteries

- **Roof:** a slope of 30–40° facing south is best. Which? says east or west gives about 15% less and north about 30% less. About 4 kWp needs at least 20 m². Avoid heavy shade.
- **Fix the roof first.** Have the rafters and covering checked. Taking panels off for a re-roof later is costly.
- **Cost:** Which? gives about £7,600 for 4.5 kWp, with a payback of roughly 11–12 years facing south and 16–18 years for a partly shaded east roof, at June 2025 prices.
- **Payment for exports:** the Smart Export Guarantee covers Great Britain, not Northern Ireland. You need a meter that records exports half-hourly, and an MCS or Flexi-Orb certificate. Rates vary widely, so compare them.
- **Planning, England:** usually permitted development if panels stay below the roof's highest point and project no more than 200 mm from a pitched roof, or 600 mm above a flat one. New limits for walls and plug-in panels started on 27 August 2026. Either set can be used until 27 August 2027. Listed buildings and conservation areas differ. See the [Planning Portal](https://www.planningportal.co.uk/permission/common-projects/solar-panels/planning-permission-solar-equipment-mounted-on-a-house-or-a-block-of-flats-or-on-a-building/).
- **Electricity network:** the operator is always told. Small systems (up to 16 A per phase) are notified within 28 days of commissioning. Larger ones, and many with a battery, need permission **before** connection. Ask the installer to show you which applies.
- **Before signing:** a surveyor should visit, and the quote should show expected output with your shading. Ask where the battery and inverter go. Tell your home insurer.

## Stoves and fires

- **Health.** Burning wood indoors adds fine particle pollution, and there is no known safe level. Think twice if anyone at home has a heart or lung condition.
- **Smoke control areas, England:** a penalty of up to £300 for chimney smoke, and up to £1,000 for burning unauthorised fuel in an appliance that isn't exempt. Check your address and the appliance before buying.
- **New stoves** must meet Ecodesign limits. The government consulted on tighter rules in early 2026 and Which? reported no outcome yet, so check before you buy.
- **Installation:** a HETAS installer or building control for solid fuel, Gas Safe for gas. Existing chimneys need inspecting, and often lining.
- **Carbon monoxide alarm, England:** required when any fixed gas, oil or solid fuel appliance is installed or replaced, except one used only for cooking. A Which? page describes alarms as only strongly recommended outside Scotland for gas fires. That is out of date for England.
- **Every year:** sweep the chimney, and service gas appliances.

## What to record

Put choices in the [specification](../../templates/project/delivery/04-specification.md), compare offers with the [specialist quote sheet](../../templates/project/delivery/05b-specialist-quotes.md), and file certificates in the [handover file](../../templates/project/delivery/11-handover.md).

Sources: [sources.md](sources.md#energy-and-heating).

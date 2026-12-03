// Made-up names for the demo library. Nothing here is a real release.

export const DEMO_ARTISTS = [
  ["Alder & Vane", ["Slow Weather", "Lantern Years"]], ["Bellwether", ["Copper Hours", "Salt and Signal", "Small Hours Radio"]],
  ["Calloway Drive", ["Night Freight", "Motel Aurora"]], ["Dust Cartographers", ["Maps of Nowhere", "The Long Way Down", "Parallel Roads (Disc 1)", "Parallel Roads (Disc 2)"]],
  ["Eastbound Ferries", ["Harbour Lights"]], ["Fenwick Hall", ["Winter Rooms", "Open Windows"]],
  ["Gilded Static", ["Neon Gospel", "Afterimage", "Signal Bloom"]], ["Hollow Pines", ["Cedar Smoke", "Under the Canopy"]],
  ["Ivy Marlow", ["Paper Planets"]], ["Jessamy Kane", ["Quiet Fire", "Tidewater"]], ["Kite Season", ["Windward", "Low Sun High Fences"]],
  ["Low Tide Club", ["Sandbar Sessions", "Midnight Swim", "Brine"]], ["Marrow", ["Bone China", "Ash Wednesday"]],
  ["Night Bureau", ["After Hours Index", "Case Files", "The Blue Lamp"]], ["Orchard Row", ["Windfall", "Cider Weather"]],
  ["Paper Moons", ["Origami Sky", "Folded Light"]], ["Quiet Engines", ["Idle Speed", "Torque", "Slipstream"]],
  ["Red Kestrel", ["Thermals", "Hover"]], ["Salt Meridian", ["Greenwich Mean", "Dead Reckoning", "Tide Tables"]],
  ["The Tin Hours", ["Clockwork Heart", "Brass Hymnal"]], ["Umber", ["Pigment", "Raw Sienna", "Burnt Orange Sky"]],
  ["Velvet Ordnance", ["Soft Power"]], ["Wren Atlas", ["Field Notes", "Migration", "Nest"]], ["Xylo Pines", ["Marimba Moon", "Glass Forest"]],
  ["Yarrow", ["Wild Meadow", "Roots and Rhizomes"]], ["Zero Hertz Choir", ["Infrasound", "Standing Waves", "Resonant Body"]]
];
export const W_ADJ = ["Amber", "Hollow", "Velvet", "Paper", "Midnight", "Copper", "Silver", "Quiet", "Wild", "Slow", "Glass", "Northern", "Burning", "Distant", "Gentle", "Neon", "Salt", "Rusted", "Golden", "Lonely"];
export const W_NOUN = ["Harbour", "Morning", "Letters", "Engine", "Garden", "Telegraph", "Orchard", "River", "Satellite", "Lantern", "Window", "Compass", "Weather", "Station", "Fever", "Cathedral", "Horizon", "Ghost", "Kingdom", "Season"];

export const DEMO_PODS = [
  ["The Long Wire", "Marta Okafor", ["telegraph", "cables", "signals", "relays", "exchanges", "static"]],
  ["Garden Hour", "Dennis & Priya", ["roses", "compost", "greenhouses", "seeds", "hedges", "pruning"]],
  ["Signal & Noise", "Hollis Reed", ["chips", "batteries", "routers", "firmware", "sensors", "protocols"]],
  ["Small Hours", "Juno Castell", ["night buses", "bakeries", "lighthouses", "owls", "insomnia"]],
  ["Matters of Fact", "The Fenwick Desk", ["tax", "tides", "the census", "maps", "rainfall"]],
  ["Slow Burn Cinema", "Ivo & Tamsin", ["noir", "westerns", "silent films", "remakes", "sequels"]],
  ["Field Recordings", "Odette Marsh", ["rivers", "markets", "trains", "woodland", "harbours"]],
  ["The Kitchen Table", "Bea Alderton", ["bread", "stock", "pickles", "spice", "leftovers"]],
  ["Run Report", "Calum Reid", ["marathons", "trail shoes", "cadence", "recovery", "hills"]],
  ["Old Houses", "Rafe & Imogen", ["damp", "roofs", "chimneys", "joinery", "lime plaster"]],
  ["Deep Time", "Dr Anwen Pryce", ["fossils", "glaciers", "basalt", "amber", "coral"]],
  ["Wired for Home", "Gavin Tull", ["zigbee", "matter", "mqtt", "firmware", "automations"]],
  ["Court Circular", "Lyle Hargreaves", ["precedent", "appeals", "juries", "contracts", "oaths"]],
  ["Atlas of Small Places", "Noor Haddad", ["islands", "villages", "crossroads", "canals", "quarries"]],
  ["Late Night Football", "Big Ron & Co", ["transfers", "penalties", "VAR", "derbies", "relegation"]],
  ["Mind the Gap", "Esme Linwood", ["habits", "sleep", "focus", "memory", "stress"]],
  ["Quiet Engines", "Tobias Wren", ["electric cars", "trains", "bikes", "ferries", "gliders"]],
  ["The Reading Room", "Cordelia Voss", ["debuts", "poetry", "translations", "biography", "crime"]],
  ["Brass & Strings", "Hal Penrose", ["brass bands", "quartets", "folk", "hymns", "busking"]],
  ["Salt Road", "Mireille Dax", ["spices", "caravans", "harbours", "maps", "bazaars"]],
  ["Lamp Post Mysteries", "Wilf & June", ["missing keys", "odd noises", "old letters", "locked rooms", "fog"]],
  ["Ten Minute Science", "Dr Ravi Anand", ["magnets", "ice", "light", "sound", "gravity"]]
];

export const DEMO_BOOKS = [["The Salt Cartographer", "Ines Marlowe"], ["A Winter of Lanterns", "Hugh Calloway"], ["Dead Reckoning at Dusk", "Tamsin Reeve"],
  ["The Clockmaker's Daughter", "Ottoline Park"], ["Harbour Lights", "Ewan Strathmore"], ["Iron & Orchard", "Delphine Roux"], ["The Quiet Engine", "Marcus Bell"],
  ["What the River Kept", "Saoirse Quinn"], ["Paper Kingdoms", "Idris Vaughan"], ["Midnight at the Observatory", "Clara Whitlock"], ["The Long Meridian", "Nils Aaberg"],
  ["Copper Skies", "Rowan Ashby"], ["The Last Telegram", "Beatrix Holt"], ["Ghost Orchard", "Felix Marren"], ["A Small Fire", "Yara Benning"],
  ["The Weather Inside", "Cormac Doyle"], ["Lantern Street", "Priya Nair"], ["Salt, Smoke and Bone", "Hester Vane"], ["The Glass Almanac", "Leopold Finch"],
  ["Northern Lights Hotel", "Greta Solberg"], ["The Borrowed Summer", "Ada Penhale"], ["Tidewater", "Jonah Pryce"], ["The Map of Quiet Places", "Maeve Tallis"],
  ["Gentle Machinery", "Arlo Kessler"], ["The Hollow Season", "Nora Fitch"], ["Rust and Roses", "Callum Ferris"]];

// station name, logo text, colours (bg, fg, accent), genre, speech or music, frequency on the dial, preset key
export const DEMO_RADIO = [
  ["Pulse FM", "Pulse", "#e8403a", "#fff", "#ff8f80", "Pop & dance", "music", 88.1, 6],
  ["Meadow Radio", "Meadow", "#f08a24", "#1a1208", "#ffb24d", "Easy listening & pop", "music", 89.6, 1],
  ["Concert Hall", "Hall", "#c1272d", "#fff", "#ff7a80", "Classical & jazz", "music", 91.3, 3],
  ["Wireless Talk", "Talk", "#1f6fb5", "#fff", "#6db5ff", "Talk & drama", "speech", 93.2, 2],
  ["Matchday Live", "Live", "#2fa8b8", "#06222a", "#6fe0ee", "News & sport", "speech", 94.9, 5],
  ["Undercurrent", "Under", "#3a8f5a", "#fff", "#7fe0a0", "Alternative", "music", 96.1, 4],
  ["Monsoon Radio", "Monsoon", "#8a3fb8", "#fff", "#d49cff", "Asian music", "music", 97.6, 0],
  ["Harbour FM", "Harbour", "#17506b", "#e6f6ff", "#7fd0f5", "Coastal pop", "music", 99.4, 0],
  ["Jazz Café", "Jazz", "#4a2a18", "#f6dcb8", "#e8b070", "Jazz", "music", 100.9, 7],
  ["Static Rock", "Rock", "#222222", "#f2ede5", "#ff5d3a", "Classic rock", "music", 102.7, 0],
  ["Deep Field", "Deep", "#14183a", "#d8dcff", "#8e9bff", "Ambient", "music", 104.2, 0],
  ["Evening Classics", "Classics", "#5a1730", "#fbe6ee", "#f08aae", "Orchestral", "music", 105.8, 0],
  ["Old Gold 60s", "60s", "#b58a12", "#201600", "#ffd24a", "Sixties hits", "music", 107.3, 0]
];
export const DEMO_SHOWS = {
  "Wireless Talk": ["The Village Green", "Dawn Chorus", "The Long Table", "Hidden Histories", "Inshore Waters", "The Allotment Hour"],
  "Matchday Live": ["Kick-off Countdown", "Final Whistle", "Night Owls", "Terrace Talk", "First Light"]
};

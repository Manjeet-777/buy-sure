"""Populate complete, spec-grounded editorial assessments for all 25 products in seed_data.json."""

from __future__ import annotations

import json
from pathlib import Path

SEED_PATH = Path(__file__).resolve().parents[1] / "data" / "buysure_seed_v2" / "seed_data.json"

ASSESSMENTS = {
    "mob-samsung-galaxy-f07-4-64": {
        "overview": "Entry-level 4G Samsung smartphone pairing a 6.7-inch 90Hz HD+ display and MediaTek Helio G99 processor with a 5000mAh battery and microSD expansion up to 2TB.",
        "key_strengths": [
            "MediaTek Helio G99 octa-core processor is capable for everyday calling, UPI, and social apps in the sub-₹12,000 segment.",
            "6.7-inch 90Hz PLS LCD offers smoother scrolling than standard 60Hz budget panels.",
            "5000mAh battery paired with an HD+ screen supports long daily runtime.",
            "Dedicated microSD expansion up to 2TB offsets the 64GB base storage.",
            "Ships with Android 15 out of the box.",
        ],
        "main_disadvantages": [
            "4G LTE only — lacks 5G connectivity as Indian networks expand 5G coverage.",
            "4GB RAM and 64GB internal storage limit heavy multitasking and large app libraries.",
            "HD+ (720 x 1600) PLS LCD is less sharp than Full HD+ or AMOLED alternatives.",
        ],
        "best_use_cases": [
            "First-time smartphone buyers prioritizing Samsung software familiarity",
            "Daily UPI payments, WhatsApp, voice calls, and YouTube viewing",
            "Secondary or backup phone with expandable local media storage",
        ],
        "who_should_buy": [
            "Budget buyers under ₹12,000 who do not require 5G",
            "Users needing microSD storage up to 2TB for photos or offline media",
        ],
        "who_should_avoid": [
            "Buyers wanting 5G future-proofing",
            "Mobile gamers or heavy multitaskers who need 6GB–8GB RAM and Full HD+ sharpness",
        ],
        "performance_assessment": "Helio G99 provides dependable entry-level responsiveness for light daily apps, though 4GB RAM constrains heavy background switching. Independent gaming benchmarks are not in the dataset.",
        "build_quality_assessment": "Listed at 184g for a 6.7-inch device, keeping it manageable for one-handed hold; frame material and drop durability ratings are not specified in the source listing.",
        "feature_usability_assessment": "Android 15 software, 90Hz refresh rate, and 50MP + 2MP rear / 8MP front cameras cover basic utility, while charging wattage is not specified in the source specs.",
        "value_for_money": "At the ₹11,999 snapshot price (29% below ₹16,999 MRP), it is practical for basic 4G use, though 5G rivals exist near this tier.",
        "buying_considerations": [
            "Confirm whether 4G-only connectivity fits your carrier plans for the next 2–3 years.",
            "Plan to use a microSD card if you store offline videos or large photo libraries beyond 64GB.",
        ],
        "questions_to_consider": [
            "Do you need 5G support in your area over the next two years?",
            "Will 4GB RAM and 64GB internal storage comfortably hold your daily apps?",
        ],
        "final_recommendation": "Consider only if you specifically want a low-cost 4G Samsung phone with Android 15 and microSD expansion; otherwise step up to a 5G 6GB/128GB model.",
    },
    "mob-realme-p4x-5g-8-128": {
        "overview": "Mid-range 5G smartphone focused on endurance and multitasking, combining a 7000mAh battery, MediaTek Dimensity 7400 Ultra, 8GB RAM, and a 6.72-inch Full HD+ display.",
        "key_strengths": [
            "Massive 7000mAh battery targets multi-day endurance between charges.",
            "MediaTek Dimensity 7400 Ultra with 8GB RAM and 128GB storage handles 5G multitasking well.",
            "6.72-inch Full HD+ display delivers sharper text and video clarity than HD+ competitors.",
            "5G network support provides carrier future-proofing.",
        ],
        "main_disadvantages": [
            "Charging wattage, weight, and thickness are not confirmed in the source specification record (a 7000mAh cell typically adds heft).",
            "Rear 50MP + 2MP and 8MP front camera hardware is modest for the ₹25,999 price bracket without a dedicated ultrawide lens.",
            "Display panel type (LCD vs AMOLED) and refresh rate are not explicitly confirmed in the stored specs.",
        ],
        "best_use_cases": [
            "Heavy commuters and travelers needing maximum battery endurance",
            "All-day 5G streaming, navigation, and multitasking",
            "Users prioritizing RAM/battery over secondary camera lenses",
        ],
        "who_should_buy": [
            "Battery-first 5G smartphone buyers who dislike carrying power banks",
            "Users wanting 8GB RAM and Full HD+ clarity in a mainstream 5G device",
        ],
        "who_should_avoid": [
            "Photography enthusiasts expecting ultrawide or telephoto versatility at ~₹26,000",
            "Buyers who prioritize a compact, featherweight handset",
        ],
        "performance_assessment": "Dimensity 7400 Ultra paired with 8GB RAM provides strong mid-range 5G headroom for daily apps and moderate gaming; sustained thermal throttling data is not available in the source.",
        "build_quality_assessment": "Chassis materials, IP rating, and exact weight are unavailable in the stored specification snapshot.",
        "feature_usability_assessment": "8GB/128GB configuration and Full HD+ 6.72-inch screen suit media consumption well, though missing charging speed specs warrant checking before purchase.",
        "value_for_money": "At the ₹25,999 snapshot price, value hinges heavily on the 7000mAh battery and Dimensity 7400 Ultra; camera-centric buyers can find stronger optics near this price.",
        "buying_considerations": [
            "Verify the bundled charger wattage and recharge time for the 7000mAh battery.",
            "Check whether the lack of an ultrawide rear camera matters for your photography.",
        ],
        "questions_to_consider": [
            "Is multi-day battery life more important to you than camera versatility?",
            "Are you comfortable with a larger 6.72-inch form factor?",
        ],
        "final_recommendation": "Strong candidate for battery-first 5G users; pause and compare if camera versatility or confirmed AMOLED specs are higher priorities.",
    },
    "mob-apple-iphone-17-256-black": {
        "overview": "Compact flagship 5G smartphone featuring Apple's A19 chip, a 6.3-inch Super Retina XDR OLED with ProMotion up to 120Hz, dual 48MP rear cameras, and 256GB storage.",
        "key_strengths": [
            "Apple A19 silicon delivers top-tier single-core and GPU performance for demanding apps and long-term iOS support.",
            "6.3-inch Super Retina XDR OLED (2622 x 1206) with ProMotion up to 120Hz combines crispness, high contrast, and fluid motion.",
            "Dual 48MP rear cameras and 18MP front camera offer high-resolution imaging.",
            "256GB base storage in this variant avoids entry-tier storage bottlenecks, at a relatively light 177g weight.",
        ],
        "main_disadvantages": [
            "High ₹89,100 snapshot price places it firmly in premium territory.",
            "Limited stock status on the checked Flipkart snapshot may affect immediate availability.",
            "Battery capacity (mAh) and wired/wireless charging speeds are not listed in the stored specification record.",
        ],
        "best_use_cases": [
            "Users wanting flagship speed and 120Hz OLED in a manageable 6.3-inch, 177g size",
            "Mobile photography, 4K video creation, and long-term iOS ecosystem use",
            "Buyers keeping a primary phone for 4–5+ years",
        ],
        "who_should_buy": [
            "iOS users upgrading from older 60Hz iPhones who want ProMotion 120Hz and 256GB storage",
            "Professionals and creators wanting a compact, lightweight flagship",
        ],
        "who_should_avoid": [
            "Value-focused buyers who do not need flagship A19 performance or iOS",
            "Users who require expandable storage or a larger 6.7-inch+ canvas",
        ],
        "performance_assessment": "Powered by the Apple A19 processor, offering flagship-class responsiveness and efficiency; sourced feedback highlights strong overall performance.",
        "build_quality_assessment": "At 177g and 6.3 inches, it offers compact flagship ergonomics; exact frame alloy and IP ingress ratings are not detailed in the stored specs.",
        "feature_usability_assessment": "ProMotion 120Hz OLED, dual 48MP cameras, 18MP front camera, and 256GB storage make it well-rounded, with sourced feedback praising camera, display, and battery.",
        "value_for_money": "At ₹89,100 (11% off ₹99,900 MRP), it carries a flagship premium but holds strong long-term value for committed iOS buyers.",
        "buying_considerations": [
            "Check stock availability and delivery timelines given the limited_stock snapshot status.",
            "Factor in the cost of a compatible USB-C power adapter if you do not already own one.",
        ],
        "questions_to_consider": [
            "Will you benefit from ProMotion 120Hz and dual 48MP cameras over a lower-priced iPhone?",
            "Is 256GB sufficient for your photo/video library without cloud upgrades?",
        ],
        "final_recommendation": "Recommended for flagship iOS buyers seeking a compact 120Hz OLED phone with 256GB storage, backed by positive sourced feedback.",
    },
    "mob-samsung-galaxy-a36-5g-8-256": {
        "overview": "Upper-mid-range 5G Samsung phone with a 6.7-inch Super AMOLED display, Snapdragon 6 Gen 3, 8GB RAM, 256GB storage, 5000mAh battery, and 45W fast charging.",
        "key_strengths": [
            "6.7-inch Super AMOLED panel provides deep blacks and vibrant contrast for media.",
            "Generous 8GB RAM and 256GB internal storage give ample headroom for apps and media.",
            "45W charging support paired with a 5000mAh battery reduces recharge downtime.",
            "50MP + 8MP rear and 12MP front camera setup includes an 8MP secondary lens beyond basic 2MP sensors.",
        ],
        "main_disadvantages": [
            "Snapdragon 6 Gen 3 sits in the mid-range tier, trailing higher-tier Snapdragon 7/8 or Dimensity chips at ₹33,999.",
            "Variant stock is marked variable in the checked snapshot, requiring color/variant confirmation.",
            "Refresh rate and IP/water-resistance ratings are not explicitly listed in the stored specs.",
        ],
        "best_use_cases": [
            "Media streaming and social browsing on a large Super AMOLED screen",
            "Long-term everyday Samsung users needing 256GB built-in storage",
            "Users who value 45W charging alongside a 5000mAh battery",
        ],
        "who_should_buy": [
            "Samsung ecosystem buyers wanting Super AMOLED and 256GB storage around ₹34,000",
            "Everyday users prioritizing display quality and charging speed over peak gaming FPS",
        ],
        "who_should_avoid": [
            "Hardcore 3D gamers seeking flagship-grade SoC performance under ₹35,000",
            "Buyers preferring compact phones under 6.4 inches",
        ],
        "performance_assessment": "Qualcomm Snapdragon 6 Gen 3 with 8GB RAM handles everyday multitasking and 5G smoothly, though raw GPU ceiling is modest for the ₹33,999 price segment.",
        "build_quality_assessment": "Exact weight, glass protection, and IP rating are not present in the stored specification fields.",
        "feature_usability_assessment": "Super AMOLED display, 256GB storage, 12MP front camera, and 45W charging offer balanced daily usability.",
        "value_for_money": "At ₹33,999 (23% below ₹43,999 MRP), it is priced for brand trust, AMOLED quality, and 256GB storage rather than raw chipset value.",
        "buying_considerations": [
            "Verify whether a 45W Samsung adapter is included in the box or sold separately.",
            "Confirm stock for the exact Dark Green 8GB/256GB variant before ordering.",
        ],
        "questions_to_consider": [
            "Do you prioritize Samsung Super AMOLED and 256GB storage over raw gaming chipset power?",
            "Are you comfortable with a large 6.7-inch handset?",
        ],
        "final_recommendation": "Solid pick for Samsung fans wanting a bright Super AMOLED screen, 256GB storage, and 45W charging; performance-focused gamers should compare Snapdragon 7/8-series rivals.",
    },
    "mob-vivo-t5-lite-5g-4-128": {
        "overview": "Budget 5G smartphone built around a large 6500mAh battery and 44W charging, paired with MediaTek Dimensity 6300, 4GB RAM, 128GB storage, and a 6.74-inch HD+ screen.",
        "key_strengths": [
            "6500mAh battery delivers extended endurance for heavy 5G daily usage.",
            "44W fast charging helps replenish the large 6500mAh battery faster than basic 15W–18W budget phones.",
            "MediaTek Dimensity 6300 provides reliable entry-level 5G connectivity.",
            "128GB internal storage gives reasonable room for apps and photos.",
        ],
        "main_disadvantages": [
            "4GB RAM restricts heavy multitasking and future OS headroom.",
            "HD+ (1600 x 720) resolution across a 6.74-inch display yields lower pixel density.",
            "Selected variant is marked out_of_stock_selected_variant in the checked snapshot, and 209g weight is noticeably heavy.",
        ],
        "best_use_cases": [
            "5G calling, messaging, and navigation with minimal charging anxiety",
            "Delivery, field, or commute use where battery capacity is critical",
            "Light media playback on a large 6.74-inch screen",
        ],
        "who_should_buy": [
            "Budget 5G buyers focused primarily on battery capacity and 44W charging",
            "Light users who do not run heavy games or many background apps",
        ],
        "who_should_avoid": [
            "Multitaskers or gamers who need at least 6GB–8GB RAM",
            "Buyers wanting a sharp Full HD+ screen or a lightweight phone under 190g",
        ],
        "performance_assessment": "Dimensity 6300 handles basic 5G tasks cleanly, but 4GB RAM is a clear bottleneck for demanding apps; sourced feedback notes strong battery life.",
        "build_quality_assessment": "Weighs 209g due to the 6500mAh battery; chassis material and ingress protection are not specified in the source.",
        "feature_usability_assessment": "50MP + auxiliary rear camera and 5MP front camera are entry-level; 44W charging and 128GB storage add practical convenience.",
        "value_for_money": "Listed at ₹19,999 snapshot (41% off ₹33,999 MRP) but currently out of stock for this 4GB/128GB variant; compare 6GB/8GB 5G alternatives if in stock at a similar price.",
        "buying_considerations": [
            "Wait for restock or check whether a 6GB/8GB RAM variant is available near the same price.",
            "Consider the 209g weight if you prefer lighter phones.",
        ],
        "questions_to_consider": [
            "Can you step up to a 6GB or 8GB RAM variant for smoother long-term multitasking?",
            "Is the 6500mAh battery worth the 209g weight and HD+ screen trade-off?",
        ],
        "final_recommendation": "Wait due to out-of-stock status on this 4GB/128GB variant, and consider a 6GB+ RAM alternative for better longevity.",
    },
    "lap-acer-aspire7-a715-79g": {
        "overview": "15.6-inch budget gaming and creator laptop combining an Intel Core 5 210H processor, NVIDIA GeForce RTX 3050 (4GB GDDR6), 16GB DDR4 RAM, and 512GB SSD.",
        "key_strengths": [
            "Dedicated NVIDIA GeForce RTX 3050 4GB GPU enables 1080p gaming, CUDA acceleration, and entry video editing.",
            "Intel Core 5 210H processor paired with 16GB RAM handles multitasking and engineering workloads.",
            "512GB SSD provides fast boot and application load times.",
            "1.99kg weight is reasonable for a 15.6-inch laptop with discrete graphics.",
        ],
        "main_disadvantages": [
            "4GB VRAM on the RTX 3050 limits modern AAA titles at high textures or heavy 3D/AI workloads.",
            "DDR4 RAM and 54Wh 4-cell battery are modest for a discrete-GPU laptop, limiting unplugged runtime.",
            "Display refresh rate and colour gamut are not specified in the stored specs (only Full HD 15.6-inch).",
        ],
        "best_use_cases": [
            "1080p esports and moderate AAA gaming on medium settings",
            "Computer science, CAD, and engineering college coursework",
            "Entry-level photo and 1080p video editing",
        ],
        "who_should_buy": [
            "Students and budget gamers needing a discrete RTX GPU under ₹85,000",
            "Users upgrading from integrated graphics who run GPU-accelerated software",
        ],
        "who_should_avoid": [
            "Professionals needing all-day battery life away from a wall outlet",
            "Gamers targeting high-refresh 1440p/ultra settings requiring 8GB+ VRAM",
        ],
        "performance_assessment": "Core 5 210H + RTX 3050 4GB + 16GB DDR4 offers solid entry-level discrete performance; sourced feedback notes occasional heating under sustained load.",
        "build_quality_assessment": "1.99kg chassis balances portability with cooling room; exact chassis material and hinge durability are not in the source specs.",
        "feature_usability_assessment": "Windows 11 Home, 512GB SSD, and 15.6-inch Full HD display cover core needs, though port selection and refresh rate require verification.",
        "value_for_money": "At the ₹81,990 snapshot price (37% off ₹130,990 MRP), it sits in a competitive discrete-GPU bracket where newer RTX 4050 deals occasionally appear on sale.",
        "buying_considerations": [
            "Check whether the 15.6-inch FHD panel is 60Hz or 144Hz and whether DDR4 RAM is upgradeable.",
            "Plan to game or render while plugged in due to the 54Wh battery.",
        ],
        "questions_to_consider": [
            "Do your workloads truly require an NVIDIA RTX GPU, or would an ultrabook serve you better?",
            "Is 4GB VRAM sufficient for the games or 3D tools you plan to run?",
        ],
        "final_recommendation": "Good entry discrete-GPU option for students and 1080p gamers; check current sale pricing against RTX 4050 alternatives before buying.",
    },
    "lap-asus-vivobook14-x1407qa": {
        "overview": "Lightweight 14-inch Windows 11 laptop powered by the Qualcomm Snapdragon X ARM processor, 16GB LPDDR5X RAM, and 512GB SSD at 1.49kg.",
        "key_strengths": [
            "Compact 1.49kg weight and 14-inch FHD+ (1920 x 1200 class) screen make it highly portable for daily commuting.",
            "16GB fast LPDDR5X memory supports smooth browser-heavy and Office multitasking.",
            "Qualcomm Snapdragon X architecture is designed for quiet, power-efficient productivity.",
            "512GB SSD offers fast, roomy storage for documents and coursework.",
        ],
        "main_disadvantages": [
            "ARM-based Windows on Snapdragon X can have compatibility quirks with older x86 drivers, kernel anti-cheat games, or legacy engineering software.",
            "Integrated Qualcomm Adreno graphics and 60Hz panel are not suited for modern 3D gaming.",
            "Exact battery capacity (Wh) and port list are not specified in the stored specs.",
        ],
        "best_use_cases": [
            "Daily university classes, Office 365, note-taking, and heavy browser research",
            "Remote work, video calls, and travel-friendly productivity",
            "Writers, business students, and web-first workflows",
        ],
        "who_should_buy": [
            "Students and professionals prioritizing 1.49kg portability and 16GB LPDDR5X RAM",
            "Users whose apps are native ARM64 or web/Office-based",
        ],
        "who_should_avoid": [
            "Gamers or users relying on x86-only CAD, MATLAB plugins, or legacy peripherals",
            "Creators needing a high-refresh or colour-calibrated OLED/discrete-GPU workstation",
        ],
        "performance_assessment": "Snapdragon X with 16GB LPDDR5X is snappy for productivity and web apps, though x86 emulation overhead can affect unsupported legacy software.",
        "build_quality_assessment": "1.49kg weight supports easy backpack carry; chassis materials and MIL-STD ratings are not listed in the stored specs.",
        "feature_usability_assessment": "16:10-class FHD+ 14-inch display provides extra vertical workspace over 16:9 panels, paired with Windows 11 Home and 512GB SSD.",
        "value_for_money": "At ₹66,501 (19% off ₹81,985 MRP), it offers modern 16GB LPDDR5X portability, provided your software stack runs cleanly on Windows on ARM.",
        "buying_considerations": [
            "Verify Windows on ARM compatibility for every required college or work application.",
            "Confirm USB-A/HDMI/Type-C port availability for your accessories.",
        ],
        "questions_to_consider": [
            "Do any of your essential apps or printers require traditional x86-64 Windows drivers?",
            "Is a 14-inch 60Hz screen large enough for your daily split-screen work?",
        ],
        "final_recommendation": "Recommended for portable Office/web productivity if your software is ARM-compatible; x86-dependent engineering users should choose an Intel or AMD laptop.",
    },
    "lap-hp-victus-15-fb3102ax": {
        "overview": "High-performance 15.6-inch gaming laptop featuring AMD Ryzen 7 260, NVIDIA GeForce RTX 5050 (8GB GDDR7), 16GB DDR5 RAM, 1TB SSD, and a 144Hz IPS display.",
        "key_strengths": [
            "NVIDIA GeForce RTX 5050 with 8GB GDDR7 VRAM provides strong modern 1080p gaming and AI/creator acceleration.",
            "AMD Ryzen 7 260 paired with 16GB DDR5 RAM and a 1TB SSD delivers high-speed multitasking and generous storage.",
            "15.6-inch Full HD IPS 144Hz display (300 nits) ensures smooth motion for fast-paced games.",
            "70Wh 4-cell battery is larger than entry gaming laptops.",
        ],
        "main_disadvantages": [
            "At 2.29kg (plus power brick), it is heavy for daily campus or travel carry.",
            "High ₹1,34,500 snapshot price demands serious gaming or creator usage to justify.",
            "Fan noise and thermal behaviour under full RTX 5050 load are not measured in the dataset.",
        ],
        "best_use_cases": [
            "High-FPS 1080p AAA and competitive esports gaming",
            "3D rendering, Blender, video editing, and local AI experimentation",
            "Desktop-replacement workstation for engineering and media students",
        ],
        "who_should_buy": [
            "Gamers and creators wanting 8GB GDDR7 RTX 5050 graphics, 1TB SSD, and a 144Hz IPS screen",
            "Buyers prioritizing performance over ultra-thin portability",
        ],
        "who_should_avoid": [
            "Frequent travelers or students who carry a laptop across campus all day",
            "Office-only users who do not need a dedicated GPU",
        ],
        "performance_assessment": "Ryzen 7 260 + RTX 5050 8GB GDDR7 + 16GB DDR5 is the strongest compute/graphics pairing in the dataset; sourced feedback highlights strong gaming performance alongside expected weight/heat trade-offs.",
        "build_quality_assessment": "2.29kg chassis accommodates cooling for the Ryzen 7 and RTX 5050; exact hinge and chassis materials are not specified in the source.",
        "feature_usability_assessment": "144Hz 300-nit IPS display, 1TB SSD, and 70Wh battery provide a complete gaming setup out of the box.",
        "value_for_money": "At ₹1,34,500 (18% off ₹1,64,309 MRP), it targets enthusiasts; verify whether competing RTX 4060/5060 configurations offer better price-to-performance.",
        "buying_considerations": [
            "Account for the 2.29kg laptop plus charger weight if you commute daily.",
            "Check RAM upgradability if you plan to expand from 16GB to 32GB DDR5 later.",
        ],
        "questions_to_consider": [
            "Will you carry this 2.29kg machine daily, or will it mostly stay on a desk?",
            "Do your games or creative apps make full use of 8GB GDDR7 VRAM?",
        ],
        "final_recommendation": "Top-tier choice in this lineup for 1080p 144Hz gaming and creator workloads, provided you accept the 2.29kg weight and ₹1.34L price.",
    },
    "lap-hp-15r-g9-2025": {
        "overview": "Mainstream 15.6-inch everyday laptop with a 13th Gen Intel Core i3-1315U processor, 16GB DDR4 RAM, 512GB SSD, and Windows 11 Home at 1.6kg.",
        "key_strengths": [
            "16GB DDR4 RAM and 512GB SSD prevent the slowdowns common in 8GB/256GB budget laptops.",
            "13th Gen Intel Core i3-1315U provides reliable x86 compatibility for all Windows software and legacy apps.",
            "Relatively light 1.6kg weight for a 15.6-inch machine.",
            "Ships with Windows 11 Home pre-installed for ready-to-use office and study setup.",
        ],
        "main_disadvantages": [
            "15.6-inch HD (1366x768 class) display is noticeably less sharp than Full HD (1920x1080) rivals near ₹60,000.",
            "Small 41Wh 3-cell battery (listing claim up to 6 hours) limits full-day unplugged work.",
            "Intel UHD integrated graphics are unsuitable for 3D gaming or GPU rendering.",
        ],
        "best_use_cases": [
            "Office documents, spreadsheets, tally/accounting, and web browsing",
            "Students needing guaranteed x86 Windows software compatibility",
            "Home study and video conferencing at a desk",
        ],
        "who_should_buy": [
            "Buyers wanting 16GB RAM, 512GB SSD, and x86 Intel compatibility in a 1.6kg 15.6-inch chassis",
            "Users who connect to an external Full HD monitor at a desk",
        ],
        "who_should_avoid": [
            "Buyers expecting a crisp Full HD IPS display at ~₹59,850",
            "Users needing 8+ hours of battery life or dedicated gaming graphics",
        ],
        "performance_assessment": "Core i3-1315U with 16GB RAM handles everyday Office and browser tasks smoothly; sourced feedback praises everyday responsiveness while noting basic display and battery limits.",
        "build_quality_assessment": "At 1.6kg it is easy to move around the home or office; chassis materials are not specified in the source.",
        "feature_usability_assessment": "Windows 11 Home and 512GB SSD work well for routine tasks, held back primarily by the HD-resolution 60Hz screen.",
        "value_for_money": "At ₹59,850 (25% off ₹79,990 MRP), the 16GB/512GB spec is welcome, but an HD-only screen at this price is a significant value drawback.",
        "buying_considerations": [
            "Confirm whether the HD display resolution meets your comfort level for reading text.",
            "Carry the charger for longer workdays given the 41Wh battery.",
        ],
        "questions_to_consider": [
            "Would you be happier with a Full HD (1920x1080) laptop in the same ₹55,000–₹65,000 range?",
            "Will 6 hours (claimed maximum) of battery life suffice for your schedule?",
        ],
        "final_recommendation": "Acceptable for desk-bound x86 Office work with 16GB/512GB, but most buyers at ₹60,000 should prioritize a Full HD IPS display.",
    },
    "lap-asus-vivobook-s16-oled-s3607qa": {
        "overview": "Large 16-inch thin-and-light laptop (1.74kg) powered by Qualcomm Snapdragon X, 16GB RAM, and 512GB SSD with an OLED-labelled 60Hz display.",
        "key_strengths": [
            "16-inch OLED-labelled screen gives generous workspace and high contrast for movies and split-screen work.",
            "1.74kg weight is notably light for a 16-inch laptop.",
            "Qualcomm Snapdragon X with 16GB RAM and 512GB SSD targets quiet, efficient everyday productivity.",
            "Ships with Windows 11 Home and integrated Qualcomm Adreno graphics for everyday web and Office workflows.",
        ],
        "main_disadvantages": [
            "Listing has conflicting/ambiguous display notes (OLED-labelled vs FHD+ 60Hz), requiring exact panel verification before buying.",
            "ARM-based Snapdragon X may not run legacy x86 drivers, anti-cheat games, or specialized plugins cleanly.",
            "Currently marked not_deliverable_in_checked_location in the saved Flipkart snapshot.",
        ],
        "best_use_cases": [
            "Large-screen document editing, spreadsheets, and split-window multitasking",
            "Media streaming and entertainment on a 16-inch canvas",
            "Portable big-screen productivity for ARM-compatible workflows",
        ],
        "who_should_buy": [
            "Productivity users who want a 16-inch screen under 1.8kg with 16GB RAM",
            "Web/Office-centric users comfortable with Windows on ARM",
        ],
        "who_should_avoid": [
            "Gamers or engineers needing x86 software or discrete graphics",
            "Buyers who need immediate delivery if pin-code availability remains restricted",
        ],
        "performance_assessment": "Snapdragon X and 16GB RAM deliver responsive Office and streaming performance, subject to Windows-on-ARM app compatibility.",
        "build_quality_assessment": "1.74kg weight for a 16-inch chassis is well balanced; metal-body note appears in the URL slug, though full chassis durability specs are unavailable.",
        "feature_usability_assessment": "16-inch format and 512GB SSD aid productivity, while 60Hz refresh rate and Adreno integrated graphics keep it strictly non-gaming.",
        "value_for_money": "At ₹76,990 (44% off ₹1,37,990 MRP), it is competitively priced for a large-screen 16GB ultrabook if delivery and exact OLED panel specs are confirmed.",
        "buying_considerations": [
            "Verify pin-code delivery availability and confirm exact OLED panel specifications on the seller page.",
            "Check ARM64 compatibility for your essential desktop apps.",
        ],
        "questions_to_consider": [
            "Is the listing deliverable to your pin code?",
            "Do your daily tools run natively on Windows on ARM?",
        ],
        "final_recommendation": "Promising large-screen productivity option if deliverable to your location and your apps support Snapdragon X; verify the exact OLED panel details first.",
    },
    "tab-redmi-pad-2-8-128-wifi": {
        "overview": "11-inch Wi-Fi Android 15 tablet featuring a sharp WQXGA (2560 x 1600 class) display, MediaTek Helio G100-Ultra, 8GB RAM, 128GB expandable storage, and a 9000mAh battery.",
        "key_strengths": [
            "11-inch WQXGA (2560 x 1600 class) screen offers crisp text and video detail.",
            "Large 9000mAh battery supports extended reading, streaming, and study sessions.",
            "8GB RAM and 128GB storage (expandable up to 2TB) provide strong headroom in this price tier.",
            "Ships with Android 15.",
        ],
        "main_disadvantages": [
            "Wi-Fi only — no cellular SIM/5G data support on the move.",
            "MediaTek Helio G100-Ultra is a mid-range chip, not built for demanding 3D gaming.",
            "8MP rear / 5MP front cameras are basic, suited mainly for document scans and video calls.",
        ],
        "best_use_cases": [
            "PDF reading, lecture notes, and online classes",
            "OTT video streaming on a high-resolution 11-inch screen",
            "Casual browsing and e-book consumption at home or campus Wi-Fi",
        ],
        "who_should_buy": [
            "Students and media viewers wanting a sharp WQXGA display and 9000mAh battery around ₹24,000",
            "Users needing microSD expansion up to 2TB",
        ],
        "who_should_avoid": [
            "Commuters who require built-in 4G/5G cellular connectivity",
            "Heavy mobile gamers or users needing desktop-class tablet productivity",
        ],
        "performance_assessment": "Helio G100-Ultra with 8GB RAM handles streaming, note-taking, and split-screen study smoothly; sourced feedback praises display clarity and battery life.",
        "build_quality_assessment": "Chassis weight, speaker count, and stylus support details are not specified in the stored source record.",
        "feature_usability_assessment": "WQXGA screen, Android 15, and 2TB microSD support make it practical for study and entertainment without cellular extras.",
        "value_for_money": "At ₹23,999 (23% off ₹30,999 MRP), it delivers strong screen resolution and battery capacity per rupee.",
        "buying_considerations": [
            "Confirm if you need a compatible stylus or keyboard case, as none are listed as included.",
            "Ensure Wi-Fi-only connectivity matches how you use a tablet.",
        ],
        "questions_to_consider": [
            "Will you always have Wi-Fi or phone hotspot access when using the tablet?",
            "Do you need official pen support for handwritten notes?",
        ],
        "final_recommendation": "Recommended for students and media watchers wanting a sharp 11-inch WQXGA screen and 9000mAh battery on Wi-Fi.",
    },
    "tab-lenovo-tab-plus-8-128": {
        "overview": "11.5-inch 2K Wi-Fi Android 14 tablet with MediaTek Helio G99, 8GB RAM, 128GB storage, 8600mAh battery, and symmetrical 8MP front/rear cameras.",
        "key_strengths": [
            "11.5-inch 2K display provides generous, sharp viewing space for movies and reading.",
            "8GB RAM and 128GB storage handle everyday multitasking cleanly.",
            "8600mAh battery supports long unplugged media sessions.",
            "8MP front camera is slightly sharper than 5MP rivals for video calls.",
        ],
        "main_disadvantages": [
            "Ships with Android 14 rather than Android 15.",
            "Wi-Fi only with no cellular option.",
            "MediaTek Helio G99 is an older mid-range SoC unsuitable for heavy 3D gaming; limited stock in snapshot.",
        ],
        "best_use_cases": [
            "Home movie watching, YouTube, and web browsing",
            "Video calls and online meetings on an 11.5-inch screen",
            "Reading digital textbooks and magazines",
        ],
        "who_should_buy": [
            "Media-first buyers looking for an 11.5-inch 2K tablet near ₹21,000",
            "Users prioritizing a larger screen over the latest Android version",
        ],
        "who_should_avoid": [
            "Buyers wanting Android 15 out of the box or long-term major OS guarantees",
            "Users needing cellular data or high-end gaming performance",
        ],
        "performance_assessment": "Helio G99 with 8GB RAM delivers reliable everyday UI fluidity and video playback, though it is not designed for heavy 3D titles.",
        "build_quality_assessment": "Weight, kickstand, and speaker specifications are not present in the stored source record.",
        "feature_usability_assessment": "11.5-inch 2K screen and 8MP front camera suit video calls and streaming well; charging speed and microSD support are unconfirmed in stored specs.",
        "value_for_money": "At ₹20,999 (34% off ₹32,000 MRP), it offers strong screen size and 8GB/128GB value, though OS version is one generation behind.",
        "buying_considerations": [
            "Check Lenovo's Android update policy if long-term OS upgrades matter to you.",
            "Verify stock availability given the in_stock_limited snapshot status.",
        ],
        "questions_to_consider": [
            "Are you comfortable starting on Android 14 instead of Android 15?",
            "Is Wi-Fi-only connectivity enough for your daily use?",
        ],
        "final_recommendation": "Good value 11.5-inch 2K media tablet around ₹21,000 if Android 14 and Wi-Fi-only fit your needs.",
    },
    "tab-apple-ipad-a16-2025-128-wifi": {
        "overview": "11-inch Liquid Retina iPadOS tablet powered by the Apple A16 chip, with 128GB storage, 12MP front and rear cameras, and a 7698mAh battery (Wi-Fi only).",
        "key_strengths": [
            "Apple A16 chip far outpaces budget Android tablet processors in CPU, GPU, and creative app speed.",
            "11-inch Liquid Retina display paired with iPadOS provides rich tablet-optimized app ecosystem support.",
            "12MP front and 12MP rear cameras support sharp video calls and document scanning.",
            "128GB base storage doubles older 64GB entry iPads.",
        ],
        "main_disadvantages": [
            "Higher ₹49,900 snapshot price compared to Android media tablets, with no MRP discount shown.",
            "Wi-Fi only and lacks microSD storage expansion.",
            "Apple Pencil and keyboard accessories must be purchased separately.",
        ],
        "best_use_cases": [
            "College note-taking, GoodNotes/Notability, and iPadOS productivity apps",
            "Photo editing, digital illustration, and smooth tablet gaming",
            "Long-term 4–5+ year tablet ownership within the Apple ecosystem",
        ],
        "who_should_buy": [
            "Students and creatives wanting reliable iPadOS app support and A16 speed",
            "iPhone/Mac users seeking seamless AirDrop, iCloud, and Continuity features",
        ],
        "who_should_avoid": [
            "Casual OTT-only viewers who can save ~₹25,000 with an Android tablet",
            "Users requiring cellular 5G, expandable storage, or an included stylus",
        ],
        "performance_assessment": "Apple A16 delivers smooth multitasking, fast video/photo exports, and strong gaming performance across iPadOS apps.",
        "build_quality_assessment": "Exact weight and dimensions are not listed in the stored specs, though iPadOS build longevity is supported by strong app/OS lifecycle.",
        "feature_usability_assessment": "12MP cameras, 128GB storage, and 7698mAh battery provide dependable all-round usability; display refresh rate is not specified in stored specs.",
        "value_for_money": "At ₹49,900, hardware specs per rupee are pricier than Android tablets, but A16 longevity and iPadOS apps justify the cost for productivity users.",
        "buying_considerations": [
            "Budget extra for an Apple Pencil and protective folio if you plan to take handwritten notes.",
            "Confirm which Apple Pencil generation is compatible with the iPad A16 (2025).",
        ],
        "questions_to_consider": [
            "Do you need iPadOS-exclusive apps, or is an Android tablet enough for video and reading?",
            "Will 128GB non-expandable storage suffice for your files?",
        ],
        "final_recommendation": "Recommended for students, creatives, and Apple ecosystem users who want long-term iPadOS performance and 128GB base storage.",
    },
    "tab-samsung-tab-s10-fe-plus-8-128": {
        "overview": "Large 13.1-inch Wi-Fi + 5G Android 15 tablet featuring Samsung Exynos 1580, 8GB RAM, 128GB storage, 10090mAh battery, and an included S Pen.",
        "key_strengths": [
            "Expansive 13.1-inch display gives laptop-like canvas for split-screen study, PDFs, and drawing.",
            "Includes S Pen in the box, avoiding extra stylus purchase cost.",
            "Supports both Wi-Fi and 5G cellular connectivity for work anywhere.",
            "10090mAh battery and Android 15 support full-day mobile sessions.",
        ],
        "main_disadvantages": [
            "13.1-inch footprint is bulky for handheld reading on a couch or commute.",
            "Samsung Exynos 1580 is a mid-range SoC at a ₹49,998 price point where Apple A16 or flagship Snapdragon chips compete.",
            "128GB base storage may fill up if storing large creative projects offline (microSD support unconfirmed in stored specs).",
        ],
        "best_use_cases": [
            "Digital art, handwritten lecture notes, and PDF annotation with the included S Pen",
            "On-the-go 5G remote work and split-screen document review",
            "Large-screen media consumption and DeX-style desk productivity",
        ],
        "who_should_buy": [
            "Students and professionals who want a 13.1-inch canvas, 5G, and an included S Pen",
            "Android users who prefer a giant screen without buying a separate stylus",
        ],
        "who_should_avoid": [
            "Users wanting a compact, one-hand-friendly 10–11 inch tablet",
            "Buyers prioritizing peak flagship gaming/rendering silicon at ₹50,000",
        ],
        "performance_assessment": "Exynos 1580 with 8GB RAM handles split-screen notes, 5G browsing, and media cleanly, though heavy 3D rendering trails flagship SoCs.",
        "build_quality_assessment": "Exact weight and IP rating are not listed in the stored specs, though the 13.1-inch chassis is inherently less pocketable.",
        "feature_usability_assessment": "Bundled S Pen, 5G SIM support, 13MP rear / 12MP front cameras, and 10090mAh battery deliver strong out-of-the-box utility.",
        "value_for_money": "At ₹49,998 (34% off ₹75,999 MRP), bundling 5G and the S Pen adds clear practical value over Wi-Fi-only tablets that charge extra for a pen.",
        "buying_considerations": [
            "Check desk/bag space and weight comfort for a 13.1-inch tablet.",
            "Verify whether microSD expansion is supported if 128GB feels tight.",
        ],
        "questions_to_consider": [
            "Do you actually need 5G and a 13.1-inch screen, or would an 11-inch Wi-Fi tablet be easier to hold?",
            "Will you regularly use the included S Pen for notes or sketching?",
        ],
        "final_recommendation": "Strong choice for note-takers and mobile 5G professionals who value a 13.1-inch display and bundled S Pen.",
    },
    "tab-motorola-pad-60-neo-8-128-wifi": {
        "overview": "11-inch Wi-Fi Android 15 tablet powered by MediaTek Dimensity 6300, 8GB RAM, 128GB storage, and a 7040mAh battery.",
        "key_strengths": [
            "8GB RAM and 128GB storage support smooth everyday multitasking.",
            "Ships with Android 15 out of the box.",
            "MediaTek Dimensity 6300 provides reliable day-to-day responsiveness.",
            "11-inch screen size balances portability and reading comfort.",
        ],
        "main_disadvantages": [
            "7040mAh battery is smaller than 8600mAh–9000mAh competitors like Redmi Pad 2 and Lenovo Tab Plus.",
            "Wi-Fi only with no cellular data support.",
            "Exact display resolution, refresh rate, and stylus support are not specified in the stored specs, while ₹29,999 sits above Redmi Pad 2.",
        ],
        "best_use_cases": [
            "Web browsing, social apps, and online video classes",
            "Lightweight everyday tablet carry around home or office",
            "Clean Android 15 tablet usage",
        ],
        "who_should_buy": [
            "Users preferring Motorola's Android 15 experience in an 11-inch 8GB/128GB tablet",
            "Casual media and browsing users who charge nightly",
        ],
        "who_should_avoid": [
            "Value hunters comparing battery and resolution specs against ~₹24,000 WQXGA tablets",
            "Users needing 5G cellular connectivity or multi-day heavy battery endurance",
        ],
        "performance_assessment": "Dimensity 6300 with 8GB RAM handles everyday apps and streaming smoothly, though GPU headroom is entry-to-mid-range.",
        "build_quality_assessment": "Weight, materials, and speaker specs are not available in the stored source record.",
        "feature_usability_assessment": "8MP rear / 5MP front cameras and Wi-Fi-only connectivity cover basics; missing panel resolution details should be checked before ordering.",
        "value_for_money": "At ₹29,999 (40% off ₹50,000 MRP), value is weaker than Redmi Pad 2 (₹23,999, 9000mAh, WQXGA) unless you specifically prefer Motorola's software.",
        "buying_considerations": [
            "Confirm the exact screen resolution and refresh rate on the product listing.",
            "Compare battery capacity (7040mAh vs 9000mAh) against sub-₹25,000 alternatives.",
        ],
        "questions_to_consider": [
            "Does the 7040mAh battery cover your typical unplugged usage?",
            "Why choose this at ₹29,999 over higher-battery WQXGA tablets around ₹24,000?",
        ],
        "final_recommendation": "Capable everyday Android 15 tablet, but compare carefully against lower-priced 9000mAh WQXGA competitors before purchasing at ₹29,999.",
    },
    "mouse-dell-wm118": {
        "overview": "Budget ambidextrous 1000 DPI wireless optical mouse using a 2.4GHz USB nano receiver with up to 12 months claimed battery life.",
        "key_strengths": [
            "Simple plug-and-play 2.4GHz USB nano receiver requires no pairing or software.",
            "Ambidextrous shape suits both left- and right-handed users.",
            "Up to 12-month claimed battery life minimizes AA/AAA battery swaps.",
            "Affordable ₹679 snapshot price backed by high marketplace rating volume (38,584 ratings).",
        ],
        "main_disadvantages": [
            "Fixed 1000 DPI sensitivity with no adjustable DPI button.",
            "Requires a USB-A port for the nano receiver (no Bluetooth for dongle-free laptops/tablets).",
            "Basic 3-button layout with no side thumb buttons or silent-click rating.",
        ],
        "best_use_cases": [
            "Daily office spreadsheets, documents, and web browsing",
            "Student laptop and desktop lab setups",
            "Left- or right-handed shared workstations",
        ],
        "who_should_buy": [
            "Office and student users wanting a reliable, inexpensive 2.4GHz Dell mouse",
            "Desktop/laptop users with an available USB-A port",
        ],
        "who_should_avoid": [
            "MacBook/ultrabook users without USB-A ports who prefer Bluetooth",
            "Gamers or designers wanting adjustable DPI and extra programmable buttons",
        ],
        "performance_assessment": "1000 DPI optical tracking is tuned for standard office cursor control; sourced feedback notes dependable everyday tracking alongside occasional dongle/switch wear.",
        "build_quality_assessment": "Lightweight plastic office mouse; exact weight and switch click-lifespan are not specified in the source.",
        "feature_usability_assessment": "Plug-and-play 2.4GHz dongle and ambidextrous ergonomics make setup effortless on Windows, Linux, and desktops.",
        "value_for_money": "At ₹679, it offers straightforward brand-backed reliability for routine office work.",
        "buying_considerations": [
            "Ensure your laptop has a USB-A port or you have a USB-C adapter for the nano receiver.",
            "Check whether click noise matters in quiet study halls or shared offices.",
        ],
        "questions_to_consider": [
            "Do you prefer dongle-free Bluetooth or a dedicated 2.4GHz USB receiver?",
            "Is fixed 1000 DPI comfortable for your monitor resolution?",
        ],
        "final_recommendation": "Recommended for budget office and student setups needing a simple, reliable 2.4GHz wireless mouse.",
    },
    "mouse-logitech-b175": {
        "overview": "Widely adopted 1000 DPI ambidextrous 2.4GHz wireless optical mouse with 10m wireless range, up to 12-month battery claim, and a 3-year limited warranty.",
        "key_strengths": [
            "3-year limited domestic hardware warranty is unusually strong at ₹505.",
            "2.4GHz nano receiver supports up to 10m wireless range with simple plug-and-play.",
            "Up to 12 months claimed battery life reduces maintenance.",
            "Proven ambidextrous shape at an accessible ₹505 snapshot price (58% off ₹1,190 MRP).",
        ],
        "main_disadvantages": [
            "Fixed 1000 DPI optical sensor without sensitivity switching.",
            "No Bluetooth connectivity — requires a USB-A port for the receiver.",
            "Compact shape may feel small for large hands during long sessions, and clicks are not silent-rated.",
        ],
        "best_use_cases": [
            "Everyday home, school, and office computing",
            "Travel laptop companion where a tiny USB receiver stays plugged in",
            "Budget bulk deployment where a 3-year warranty matters",
        ],
        "who_should_buy": [
            "Value-focused buyers wanting a ₹505 wireless mouse with a 3-year Logitech warranty",
            "Left- or right-handed users needing basic 2.4GHz plug-and-play",
        ],
        "who_should_avoid": [
            "Users with large hands seeking full-palm ergonomic support",
            "Gamers or tablet users needing Bluetooth or high adjustable DPI",
        ],
        "performance_assessment": "1000 DPI optical sensor and 2.4GHz 10m wireless link cover standard office navigation reliably; not intended for competitive gaming.",
        "build_quality_assessment": "Backed by a 3-year limited domestic hardware warranty, signaling confidence in basic switch and shell durability; exact weight is unlisted.",
        "feature_usability_assessment": "Zero-driver setup and long battery claim make it frictionless for Windows/ChromeOS/macOS with USB-A.",
        "value_for_money": "At ₹505 with a 3-year warranty, it is one of the strongest value picks for basic wireless office use.",
        "buying_considerations": [
            "Confirm you have a USB-A port available for the 2.4GHz nano receiver.",
            "Consider a larger ergonomic mouse if you have large hands and work 8+ hours daily.",
        ],
        "questions_to_consider": [
            "Do you need Bluetooth for a USB-C-only laptop or tablet?",
            "Is a compact ambidextrous shell comfortable for your hand size?",
        ],
        "final_recommendation": "Recommended for budget office and student buyers seeking a dependable ₹505 wireless mouse with a 3-year warranty.",
    },
    "mouse-logitech-g102-lightsync": {
        "overview": "Wired 8000 DPI ambidextrous gaming mouse with 6 programmable buttons, 1000Hz polling rate, LIGHTSYNC RGB, 2m cable, and 2-year warranty.",
        "key_strengths": [
            "Adjustable optical sensor up to 8000 DPI suits fast gaming and high-resolution monitors.",
            "6 programmable buttons allow custom macros and in-game keybinds via software.",
            "1000Hz (1ms) polling rate and wired USB connection eliminate wireless latency and battery charging.",
            "LIGHTSYNC RGB lighting, 2m cable, and 2-year limited hardware warranty at ₹1,209.",
        ],
        "main_disadvantages": [
            "Wired-only 2m cable limits desk cleanliness and portable laptop travel.",
            "Selected variant is marked out_of_stock_selected_variant in the checked snapshot.",
            "Tactile gaming clicks and RGB styling are unnecessary for quiet office environments.",
        ],
        "best_use_cases": [
            "PC FPS, MOBA, and competitive gaming",
            "Productivity power users mapping shortcuts to 6 programmable buttons",
            "Fixed desktop setups where a 2m wired cable is ideal",
        ],
        "who_should_buy": [
            "Budget PC gamers wanting 8000 DPI, 1000Hz polling, and programmable buttons",
            "Desktop users who prefer zero battery maintenance",
        ],
        "who_should_avoid": [
            "Travelers or couch users needing wireless/Bluetooth freedom",
            "Quiet office or library users needing silent-click switches",
        ],
        "performance_assessment": "Up to 8000 DPI and 1000Hz polling rate deliver responsive, low-latency tracking far beyond 1000 DPI office mice.",
        "build_quality_assessment": "Includes a 2m cable and 2-year limited hardware warranty; exact weight and switch rating are not in the stored specs.",
        "feature_usability_assessment": "6 programmable buttons and LIGHTSYNC RGB add customization, though software is needed for full button/RGB tuning.",
        "value_for_money": "At ₹1,209 (39% off ₹1,995 MRP), it offers strong entry gaming specs, though currently out of stock in the saved snapshot.",
        "buying_considerations": [
            "Wait for restock or check alternate colorways if this listing remains out of stock.",
            "Verify you are comfortable managing a 2m wired USB cable on your desk.",
        ],
        "questions_to_consider": [
            "Do you prefer wired zero-latency performance or wireless desk convenience?",
            "Will you use the 6 programmable buttons and high-DPI sensitivity?",
        ],
        "final_recommendation": "Wait for restock on this exact listing; when available near ₹1,209, it is a strong entry-level wired gaming mouse.",
    },
    "mouse-logitech-m196": {
        "overview": "Compact Off-White Bluetooth 1000 DPI ambidextrous wireless mouse with fast pairing and up to 12 months claimed battery life.",
        "key_strengths": [
            "Direct Bluetooth wireless connectivity frees up laptop USB ports and avoids losing a dongle.",
            "Works easily with USB-C-only ultrabooks, tablets, and macOS/Windows laptops.",
            "Ambidextrous design and up to 12-month battery claim suit travel.",
            "Affordable ₹645 snapshot price (43% off ₹1,125 MRP).",
        ],
        "main_disadvantages": [
            "Bluetooth-only — no 2.4GHz USB dongle for BIOS menus or desktops without Bluetooth.",
            "Fixed 1000 DPI sensitivity with no DPI toggle or extra thumb buttons.",
            "Warranty duration and silent-click status are not specified in the stored specs.",
        ],
        "best_use_cases": [
            "Modern USB-C-only laptops (MacBook, thin ultrabooks) without USB-A ports",
            "Tablet productivity setups (iPad/Android) needing a compact mouse",
            "Travel and café work where dongles are easy to misplace",
        ],
        "who_should_buy": [
            "Laptop and tablet users who want a clean, dongle-free Bluetooth mouse under ₹700",
            "Left- or right-handed travelers wanting lightweight portability",
        ],
        "who_should_avoid": [
            "Desktop PC users without built-in Bluetooth adapters",
            "Gamers or users needing high DPI or dual 2.4GHz + Bluetooth switching",
        ],
        "performance_assessment": "1000 DPI optical tracking suits everyday cursor work; sourced feedback notes easy Bluetooth pairing alongside basic feature simplicity.",
        "build_quality_assessment": "Compact ambidextrous Off-White shell; exact weight and warranty term are unavailable in the stored specs.",
        "feature_usability_assessment": "Dongle-free Bluetooth fast pairing and 12-month battery claim make it convenient for mobile laptop users.",
        "value_for_money": "At ₹645, it is an affordable branded Bluetooth alternative to dongle-only mice.",
        "buying_considerations": [
            "Confirm your target PC or tablet has working Bluetooth.",
            "Verify Logitech's regional warranty coverage on the seller invoice.",
        ],
        "questions_to_consider": [
            "Do you ever need to use this mouse on a desktop PC without Bluetooth?",
            "Is fixed 1000 DPI sufficient for your screen setup?",
        ],
        "final_recommendation": "Recommended for laptop and tablet users seeking a simple, dongle-free Bluetooth mouse under ₹700.",
    },
    "mouse-flipkart-smartbuy-tc-m500": {
        "overview": "Ultra-budget rechargeable wireless mouse with dual 2.4GHz + Bluetooth connectivity, 4 DPI levels up to 1600 DPI, silent-click positioning, and RGB breathing light.",
        "key_strengths": [
            "Dual-mode 2.4GHz + Bluetooth connectivity works across both USB-A desktops and Bluetooth laptops/tablets.",
            "Rechargeable battery eliminates recurring AA/AAA battery purchases.",
            "4-level adjustable DPI up to 1600 DPI and silent-click positioning suit quiet study/office spaces.",
            "Very low ₹299 snapshot price (70% off ₹999 MRP).",
        ],
        "main_disadvantages": [
            "Currently marked out_of_stock_selected_listing in the saved Flipkart snapshot.",
            "Ultra-budget build quality and long-term battery/scroll-wheel durability are concerns at ₹299.",
            "Warranty duration and charging port type (Micro-USB vs USB-C) are not confirmed in stored specs.",
        ],
        "best_use_cases": [
            "Tight-budget dual-device switching between laptop and tablet",
            "Quiet library or shared room work using silent-click positioning",
            "Backup travel mouse where cost is the top priority",
        ],
        "who_should_buy": [
            "Budget buyers wanting dual-mode Bluetooth + 2.4GHz and rechargeable power under ₹400",
            "Users who want quiet clicks in shared spaces",
        ],
        "who_should_avoid": [
            "Heavy daily professionals or gamers needing proven 2–3 year switch durability",
            "Buyers needing immediate stock availability",
        ],
        "performance_assessment": "Up to 1600 DPI optical tracking covers basic office work; sourced feedback highlights low cost and dual-mode convenience alongside occasional durability caveats.",
        "build_quality_assessment": "Lightweight budget construction; exact materials and warranty period are unavailable in the source specs.",
        "feature_usability_assessment": "Dual wireless modes, 4 DPI levels, rechargeable battery, and RGB lighting pack unusual features for ₹299, though charging cable type should be checked.",
        "value_for_money": "Strong feature-to-price ratio at ₹299 when in stock, balanced against shorter expected lifespan than branded Logitech/Dell mice.",
        "buying_considerations": [
            "Check stock availability and verify whether it charges via USB-C or Micro-USB.",
            "Consider spending ₹505–₹679 on a Logitech/Dell mouse if a multi-year warranty is important.",
        ],
        "questions_to_consider": [
            "Would a 3-year-warranty mouse like the Logitech B175 be a safer long-term investment?",
            "Do you specifically need both Bluetooth and 2.4GHz in one budget mouse?",
        ],
        "final_recommendation": "Wait due to out-of-stock status; worthwhile only as an ultra-budget dual-mode backup mouse if restocked near ₹299.",
    },
    "mon-acer-nitro-vg240y-x1": {
        "overview": "23.8-inch Full HD IPS monitor featuring 99% sRGB colour gamut, HDR10 support, dual 2W built-in speakers, tilt stand, and a 3-year warranty.",
        "key_strengths": [
            "23.8-inch Full HD (1920x1080) IPS panel delivers wide viewing angles and crisp 1080p text.",
            "99% sRGB colour gamut and HDR10 support suit photo editing and vibrant media.",
            "Built-in 2 x 2W speakers reduce desk clutter for casual audio.",
            "Backed by a 3-year warranty at ₹10,299.",
        ],
        "main_disadvantages": [
            "Refresh rate, response time, and exact HDMI/DisplayPort list are not specified in the stored specs.",
            "Stand is tilt-only, lacking height, swivel, or pivot adjustments.",
            "Built-in 2W speakers are suitable only for basic calls/alerts, not immersive media.",
        ],
        "best_use_cases": [
            "Home office, coding, and colour-accurate web/photo work (99% sRGB)",
            "Everyday entertainment with built-in casual speakers",
            "Compact dual-monitor or single-desk setups",
        ],
        "who_should_buy": [
            "Users wanting a 23.8-inch IPS monitor with 99% sRGB colour and built-in speakers around ₹10,300",
            "Buyers valuing a 3-year warranty for study or office work",
        ],
        "who_should_avoid": [
            "Competitive gamers who need a confirmed 144Hz–165Hz+ refresh rate",
            "Users requiring a height-adjustable ergonomic stand out of the box",
        ],
        "performance_assessment": "Full HD IPS with 99% sRGB is well suited for productivity and casual gaming; exact refresh rate/response time must be verified on the seller page.",
        "build_quality_assessment": "Includes a tilt-adjustable stand and 3-year warranty; VESA mount details are not specified in the stored specs.",
        "feature_usability_assessment": "Built-in 2x2W speakers and HDR10 support add convenience, though you should confirm port compatibility (HDMI/DP/VGA) with your PC.",
        "value_for_money": "At ₹10,299 (21% off ₹12,999 MRP), it sits nicely between basic 60Hz office screens and 165Hz gaming monitors.",
        "buying_considerations": [
            "Verify the exact refresh rate and input ports (HDMI/DP) on the listing before purchase.",
            "Use a monitor riser or VESA arm if you need height adjustment.",
        ],
        "questions_to_consider": [
            "Do you need a confirmed 144Hz+ refresh rate for gaming, or is 99% sRGB colour more important?",
            "Will your desk height work with a tilt-only stand?",
        ],
        "final_recommendation": "Solid 23.8-inch IPS all-rounder for office, colour work, and casual media; verify refresh rate if you plan to game.",
    },
    "mon-lg-24mr400": {
        "overview": "23.8-inch Full HD 3-side borderless IPS monitor with 60Hz refresh rate, 5ms response time, HDMI + VGA ports, Black Stabilizer, and a 3-year warranty.",
        "key_strengths": [
            "23.8-inch Full HD IPS panel with 3-side borderless design looks clean and supports multi-monitor setups.",
            "Includes both HDMI and legacy VGA ports for compatibility with older desktops and modern laptops.",
            "LG OnScreen Control and Black Stabilizer add useful software and visibility controls.",
            "Affordable ₹7,499 snapshot price (55% off ₹16,500 MRP) with a 3-year warranty.",
        ],
        "main_disadvantages": [
            "60Hz refresh rate and 5ms response time limit smoothness for fast-paced gaming.",
            "Tilt-only stand offers no height or pivot ergonomics, and no built-in speakers.",
            "Exact brightness (nits) and sRGB coverage are not listed in the stored specs.",
        ],
        "best_use_cases": [
            "Everyday coding, spreadsheets, web research, and office work",
            "Clean dual-monitor desk setups using 3-side borderless bezels",
            "Connecting older VGA desktops alongside HDMI laptops",
        ],
        "who_should_buy": [
            "Budget office, student, and coding buyers under ₹8,000 wanting an IPS panel",
            "Users needing both HDMI and VGA ports with a 3-year LG warranty",
        ],
        "who_should_avoid": [
            "Gamers wanting 75Hz–165Hz+ fluid motion",
            "Users needing built-in speakers or height-adjustable stands",
        ],
        "performance_assessment": "60Hz / 5ms IPS performance is strictly tuned for office productivity, reading, and casual 60fps video.",
        "build_quality_assessment": "3-side borderless IPS chassis with tilt stand and 3-year warranty; exact weight and VESA pattern are unlisted.",
        "feature_usability_assessment": "HDMI + VGA ports and OnScreen Control software make multi-device office use straightforward.",
        "value_for_money": "At ₹7,499, it offers strong IPS value for budget study and office desks.",
        "buying_considerations": [
            "Plan for external speakers or headphones, as none are listed.",
            "Confirm whether an HDMI cable is included in the box.",
        ],
        "questions_to_consider": [
            "Is 60Hz adequate for your workflow, or do you play fast-paced games?",
            "Do you need built-in speakers or height adjustment?",
        ],
        "final_recommendation": "Recommended as a budget ₹7,499 Full HD IPS monitor for office, coding, and student desks.",
    },
    "mon-acer-nitro-vg240y-165hz": {
        "overview": "23.8-inch Full HD IPS gaming monitor featuring a 165Hz refresh rate, 0.5ms response time, and a 3-year warranty.",
        "key_strengths": [
            "165Hz refresh rate delivers dramatically smoother motion than 60Hz/75Hz office monitors.",
            "0.5ms response time reduces motion blur in competitive shooters and esports.",
            "IPS panel preserves better viewing angles and colour consistency than VA/TN gaming panels.",
            "3-year warranty provides solid peace of mind at ₹13,999.",
        ],
        "main_disadvantages": [
            "1080p Full HD resolution only; exact brightness, ports (HDMI/DP), and Adaptive Sync support are not detailed in stored specs.",
            "Stand adjustability and built-in speaker availability are not confirmed in the stored specs.",
            "Costs roughly ₹3,700–₹6,500 more than 60Hz–75Hz 24-inch monitors if you do not game.",
        ],
        "best_use_cases": [
            "Competitive esports (Valorant, CS2, Apex) at high frame rates",
            "Smooth 120Hz–165Hz PC gaming and fluid desktop scrolling",
            "Dual-purpose gaming and coding desk setup",
        ],
        "who_should_buy": [
            "PC gamers with a discrete GPU capable of pushing 120+ FPS at 1080p",
            "Users wanting IPS colour angles combined with 165Hz speed under ₹15,000",
        ],
        "who_should_avoid": [
            "Office-only users on 60Hz laptops who will not benefit from 165Hz",
            "4K/1440p creators needing higher pixel density than 1080p",
        ],
        "performance_assessment": "165Hz refresh rate and 0.5ms response time on an IPS panel give strong esports responsiveness; exact DisplayPort/HDMI version limits should be verified to ensure 165Hz output.",
        "build_quality_assessment": "Backed by a 3-year warranty; stand ergonomics and chassis weight are not present in the stored specs.",
        "feature_usability_assessment": "1080p on 23.8 inches keeps pixels crisp while letting mid-range GPUs (like RTX 3050/5050) hit high frame rates.",
        "value_for_money": "At ₹13,999 (20% off ₹17,500 MRP), it is competitively priced for a 165Hz IPS gaming monitor.",
        "buying_considerations": [
            "Verify DisplayPort/HDMI port specs and cable inclusion to achieve full 165Hz.",
            "Confirm FreeSync/G-Sync compatibility if you rely on variable refresh rate.",
        ],
        "questions_to_consider": [
            "Can your PC or console output 120–165 FPS to take advantage of this panel?",
            "Do you need DisplayPort on your laptop/PC to unlock 165Hz?",
        ],
        "final_recommendation": "Recommended for 1080p PC gamers wanting 165Hz IPS fluidity under ₹15,000; verify port/cable specs before checkout.",
    },
    "mon-samsung-cr50-lc27r500": {
        "overview": "27-inch curved (1800R) Full HD VA monitor with 60Hz refresh rate, 4ms response time, Flicker Free technology, slim design, and 3-year warranty.",
        "key_strengths": [
            "Large 27-inch 1800R curved canvas provides immersive viewing for movies and wide spreadsheets.",
            "VA panel typically delivers deeper native contrast than standard IPS panels for dark-room viewing.",
            "Flicker Free technology and slim design reduce eye strain and desk bulk.",
            "Backed by a 3-year Samsung warranty at ₹11,399 (45% off ₹20,700 MRP).",
        ],
        "main_disadvantages": [
            "1920x1080 Full HD across 27 inches has lower pixel density (~81 PPI), making text look softer up close than on 24-inch 1080p monitors.",
            "60Hz refresh rate and 4ms VA response time are modest for fast-paced gaming.",
            "In_stock_limited status in snapshot; exact ports and stand ergonomics are unlisted.",
        ],
        "best_use_cases": [
            "Movie watching and casual entertainment from slightly farther back",
            "Large-font spreadsheets and multi-window office layouts",
            "Curved desk aesthetics on a budget",
        ],
        "who_should_buy": [
            "Users wanting a 27-inch curved VA screen around ₹11,400 for media and casual work",
            "Buyers who sit ~65–80cm from the monitor and prefer high-contrast VA blacks",
        ],
        "who_should_avoid": [
            "Sharp-text purists and coders sitting close who will notice 1080p pixelation at 27 inches",
            "Competitive gamers needing 144Hz+ refresh rates and faster IPS response times",
        ],
        "performance_assessment": "60Hz / 4ms VA panel suits video and relaxed office tasks, though dark-transition smearing and 60Hz cap limit competitive gaming.",
        "build_quality_assessment": "Slim curved design with 3-year warranty; exact stand tilt/VESA details are unavailable in stored specs.",
        "feature_usability_assessment": "Flicker Free support helps long viewing sessions; confirm HDMI/audio port layout and cable inclusion.",
        "value_for_money": "At ₹11,399, it is an affordable entry into 27-inch curved monitors, though 24-inch 1080p IPS panels look sharper up close.",
        "buying_considerations": [
            "Consider your viewing distance: 1080p at 27 inches is best viewed slightly farther back.",
            "Check stock availability given the in_stock_limited snapshot.",
        ],
        "questions_to_consider": [
            "Do you prefer a larger 27-inch curved screen or sharper 24-inch 1080p text?",
            "Is 60Hz sufficient for your daily work and games?",
        ],
        "final_recommendation": "Good pick for casual media and larger-scale office viewing around ₹11,400; coders and close-up readers may prefer a sharper 24-inch IPS or 27-inch QHD panel.",
    },
    "mon-dell-se2425h": {
        "overview": "24-inch Full HD VA office monitor offering a 75Hz refresh rate, 3000:1 contrast ratio, 250 nits brightness, HDMI + VGA ports, and a 3-year warranty.",
        "key_strengths": [
            "3000:1 VA contrast ratio delivers deeper blacks than typical 1000:1 IPS office monitors.",
            "75Hz refresh rate feels slightly smoother than standard 60Hz office screens.",
            "Dual HDMI and VGA inputs support both modern laptops and legacy desktops.",
            "250 nits brightness and 3-year Dell warranty at a ₹7,999 snapshot price (62% off ₹21,239 MRP).",
        ],
        "main_disadvantages": [
            "VA panel has narrower off-angle colour/contrast consistency than IPS.",
            "5ms response time and 75Hz cap are not intended for competitive high-FPS gaming.",
            "In_stock_limited status; built-in speakers and height adjustment are not listed.",
        ],
        "best_use_cases": [
            "Home office, accounting, and document work in dimmer or indoor lighting",
            "Budget Dell workstation setups needing HDMI and VGA",
            "Everyday streaming and browsing with higher contrast",
        ],
        "who_should_buy": [
            "Office and student buyers under ₹8,000 who value Dell's 3-year warranty and 3000:1 contrast",
            "Users needing 75Hz smoothness over 60Hz without paying gaming-monitor prices",
        ],
        "who_should_avoid": [
            "Colour-critical photo/video editors who need wide-angle IPS colour accuracy",
            "Esports gamers seeking 144Hz–165Hz+ refresh rates",
        ],
        "performance_assessment": "75Hz refresh rate, 5ms response, 250 nits, and 3000:1 contrast make it well balanced for indoor office productivity and casual video.",
        "build_quality_assessment": "Backed by a 3-year Dell warranty; stand adjustability and VESA mount specs are not listed in the stored record.",
        "feature_usability_assessment": "HDMI + VGA connectivity covers wide hardware compatibility out of the box.",
        "value_for_money": "At ₹7,999, it competes directly with the LG 24MR400 (₹7,499), trading IPS viewing angles for 75Hz and 3000:1 VA contrast.",
        "buying_considerations": [
            "Choose between Dell SE2425H (VA 3000:1 contrast, 75Hz) and IPS rivals (wider viewing angles) based on your lighting and posture.",
            "Verify stock availability given the in_stock_limited status.",
        ],
        "questions_to_consider": [
            "Do you sit directly in front of your monitor (where VA shines) or view from side angles?",
            "Do you need external speakers since none are listed?",
        ],
        "final_recommendation": "Recommended budget ₹7,999 office monitor for indoor contrast and 75Hz smoothness, backed by a 3-year Dell warranty.",
    },
}


def main() -> None:
    with SEED_PATH.open("r", encoding="utf-8") as fh:
        data = json.load(fh)

    products = data.get("products", [])
    assert len(products) == 25, f"Expected 25 products, found {len(products)}"

    updated = 0
    for prod in products:
        pid = prod["id"]
        if pid not in ASSESSMENTS:
            raise KeyError(f"Missing assessment for {pid}")
        a = ASSESSMENTS[pid]
        ed = prod.setdefault("editorial", {})
        ed["assessment_source_label"] = "AI-generated product assessment"
        ed["overview"] = a["overview"]
        ed["key_strengths"] = a["key_strengths"]
        ed["strengths_from_specifications"] = a["key_strengths"]
        ed["main_disadvantages"] = a["main_disadvantages"]
        ed["tradeoffs_from_specifications"] = a["main_disadvantages"]
        ed["best_use_cases"] = a["best_use_cases"]
        ed["best_for"] = a["best_use_cases"]
        ed["who_should_buy"] = a["who_should_buy"]
        ed["who_should_avoid"] = a["who_should_avoid"]
        ed["not_ideal_for"] = a["who_should_avoid"]
        ed["performance_assessment"] = a["performance_assessment"]
        ed["build_quality_assessment"] = a["build_quality_assessment"]
        ed["feature_usability_assessment"] = a["feature_usability_assessment"]
        ed["value_for_money"] = a["value_for_money"]
        ed["buying_considerations"] = a["buying_considerations"]
        ed["questions_to_consider"] = a["questions_to_consider"]
        ed["final_recommendation"] = a["final_recommendation"]
        updated += 1

    with SEED_PATH.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.write("\n")

    print(f"Updated assessments for {updated} products in {SEED_PATH}")


if __name__ == "__main__":
    main()

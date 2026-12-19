"""The judge's exam: 50 true and 50 false claims with known answers.
Key: index into PRODUCTS. Review these yourself, because they are the answer key."""

CLAIMS = {
    0: {True: ["The Nova X5 is a smartphone from Zentro.", "It has a 6.5 inch AMOLED display.", "The display refreshes at 120 Hz.", "It supports 33 W fast charging.", "It comes in Midnight Black."],
        False: ["The battery lasts all weekend.", "It has a 6000 mAh battery.", "It supports wireless charging.", "Colours look richer than on an LCD phone.", "The processor handles heavy games with ease."]},
    1: {True: ["Zentro makes the Lite 2.", "It has 4 GB of RAM.", "Storage is 64 GB.", "The battery capacity is 4000 mAh.", "This smartphone pairs 4 GB RAM with 64 GB storage."],
        False: ["It is a great first phone for students.", "Storage can be expanded with a memory card.", "It has a dual camera.", "The Lite 2 is light and easy to hold.", "It has 64 GB of RAM."]},
    2: {True: ["It is rated IP68 for water resistance.", "The Orbit Pro supports wireless charging.", "It has a 200 MP main camera.", "It runs on the Snapdragon 8 Gen 3.", "The phone weighs 212 g."],
        False: ["It survives drops onto concrete.", "The camera takes sharp photos in the dark.", "It charges fully in under half an hour.", "Its OLED display measures 6.5 inches.", "The titanium frame adds strength."]},
    5: {True: ["The Basic One has 2 GB of RAM.", "It offers 32 GB of storage.", "It is made by Orrin.", "Its battery holds 3000 mAh.", "The Basic One is a smartphone."],
        False: ["It is simple enough for older relatives.", "It has a headphone jack.", "The battery gets you through the day.", "It has 3000 GB of storage.", "Its compact body fits any pocket."]},
    13: {True: ["The Ridge has a 10000 mAh battery.", "It carries an IP69K rating.", "It comes in black.", "It weighs 395 g.", "It has 256 GB of storage and 8 GB of RAM."],
         False: ["It was built for construction workers.", "It keeps working for a week without charging.", "It has a scratch-resistant screen.", "It can charge other devices.", "It is one of the lightest phones from Voltic."]},
    15: {True: ["The AquaSpin 8 is a front load washing machine.", "It offers 15 wash programs.", "It has an inverter motor.", "The noise level is 52 dB.", "A child lock is included."],
         False: ["It cuts your electricity bill.", "It removes tough stains in one wash.", "It includes a steam program.", "The spin speed is 1200 RPM.", "The inverter motor makes it last longer."]},
    17: {True: ["The EasyTop 7 is a top load machine.", "It has a capacity of 7 kg.", "Homera makes this washing machine.", "It is a washing machine with a 7 kg capacity.", "The EasyTop 7 loads from the top."],
         False: ["It suits a family of four.", "Loading from the top saves your back.", "It is gentle on delicate fabrics.", "It has a quick wash mode.", "It is a front load machine."]},
    19: {True: ["Its maximum spin speed is listed as 1600 RPM.", "It offers 20 wash programs.", "The TurboDrum 10 weighs 78 kg.", "It comes in white.", "It handles a 10 kg load."],
         False: ["Clothes come out almost dry.", "It has an inverter motor.", "It runs quietly at night.", "It has a program for every fabric.", "It holds 20 kg of laundry."]},
    22: {True: ["The Cascade 8 has a 5 Star energy rating.", "It has 10 wash programs.", "It spins at 700 RPM.", "This is a top load washing machine from Nuvio.", "The capacity is 8 kg."],
         False: ["It has an inverter motor.", "It uses less water than other machines.", "It finishes a load in thirty minutes.", "It has a 10 kg capacity.", "The sturdy drum is made of steel."]},
    27: {True: ["The Rinse Plus comes in blue.", "It has a 7.5 kg capacity.", "It has nine wash programs.", "The energy rating is 3 Star.", "Dovane makes the Rinse Plus."],
         False: ["It is cheap to run.", "It rinses away all detergent.", "It has a stylish design that brightens the laundry room.", "It has a child lock.", "The energy rating is 5 Star."]},
}

# Harder: longer sentences in the writers' own style. Each false one hides a small
# made-up part inside a correct statement.
HARD_CLAIMS = {
    0: {True: ["Meet the Zentro Nova X5, a smartphone with 8 GB of RAM and 128 GB of storage.", "It comes with a 6.5 inch AMOLED display and a 120 Hz refresh rate.", "The 5000 mAh battery supports 33 W fast charging.", "Inside, you will find the Helio G99 processor alongside 8 GB of RAM."],
        False: ["Enjoy a smooth 120 Hz refresh rate on the 6.5 inch AMOLED display.", "The Helio G99 and 8 GB of RAM make multitasking easy.", "The 64 MP main camera is ready for your special moments, day or night.", "Meet the Nova X5, a sleek Midnight Black smartphone."]},
    3: {True: ["The Kelvar Pulse 3 is an Ocean Blue smartphone with a 6000 mAh battery.", "Its 6.6 inch LCD display has a 90 Hz refresh rate.", "This phone includes 6 GB of RAM and 128 GB of storage.", "You get a 6.6 inch display and a 6000 mAh battery."],
        False: ["The 6000 mAh battery keeps you connected for longer.", "The large 6.6 inch LCD display is easy on the eyes.", "With 128 GB of storage, you will not run out of space.", "The Pulse 3 is a dependable smartphone with 6 GB of RAM."]},
    13: {True: ["The Voltic Ridge is a black smartphone with an IP69K water resistance rating.", "It pairs a 10000 mAh battery with 8 GB of RAM.", "This smartphone weighs 395 g and has 256 GB of storage.", "Discover the Ridge, a smartphone with a 10000 mAh battery."],
         False: ["With its IP69K rating, the Ridge is ready for any adventure.", "The 10000 mAh battery means fewer trips to the charger.", "At 395 g, the Ridge feels solid in the hand.", "The Ridge offers 256 GB of fast storage."]},
    15: {True: ["The Homera AquaSpin 8 is a silver front load washing machine with an 8 kg capacity.", "It spins at 1400 RPM and includes an inverter motor.", "Choose from 15 wash programs.", "It carries a 5 Star energy rating and includes a child lock."],
         False: ["The inverter motor delivers efficient performance.", "Choose from 15 wash programs to match every fabric.", "The child lock keeps your little ones safe.", "The elegant Silver finish suits modern homes."]},
    21: {True: ["The Nuvio Cascade 6.5 is a top load washing machine with a 6.5 kg capacity.", "It offers 8 wash programs and a spin speed of 740 RPM.", "This model is equipped with a child lock.", "You can choose from 8 wash programs."],
         False: ["The convenient top load design holds 6.5 kg.", "A 740 RPM spin speed helps clothes dry faster.", "The 6.5 kg capacity is ideal for smaller households.", "Its 8 simple wash programs take care of daily laundry."]},
}

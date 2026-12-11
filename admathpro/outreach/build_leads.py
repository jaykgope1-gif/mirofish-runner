"""Builds the AdMathPro lead list (researched 11 Dec 2026) into leads.html, leads.csv and leads.xlsx.

Every fact below comes from web-search results; brand websites and the Meta Ad Library are blocked from the
cloud session, so nothing here was checked on the brand's own site. Contacts marked "find" were not found.
Run: python3 build_leads.py
"""
import csv, html, json, urllib.parse
from pathlib import Path

HERE = Path(__file__).parent
WA = "081\u00a0520\u00a09868"

# fit: owner-run, sells online, product price that suits paid social (1-5)
# signal: something happening now (2026 launch, award, press, season) (1-5)
# reach: how directly Job can get to the decision-maker (1-5)
LEADS = [
    dict(name="Linamii", cat="Baby feeding (silicone)", person="Founder (posted on LinkedIn)", site="linamii.co.za",
         contact="Founder's LinkedIn post; site linamii.co.za", fit=5, sig=5, reach=3,
         signal="Launched 23 July 2026 with R23,000; founder posting publicly about early online sales.",
         opener="I saw your post about launching Linamii in July and the long search for a silicone supplier you could trust. That's exactly the kind of story that makes ads work.",
         src=[("Founder's LinkedIn post", "https://za.linkedin.com/in/sizwesin")]),
    dict(name="Rich Aunties Aesthetics", cat="Candles, diffusers, décor (Cape Town)", person="Veliswa Tiya, founder", site="richaunties.co.za",
         contact="find on richaunties.co.za", fit=5, sig=4, reach=2,
         signal="Sep 2026 Vuk'uzenzele profile; brought the website back as a second sales channel next to markets.",
         opener="I read the Vuk'uzenzele piece on how you built Rich Aunties from R500 and brought the website back as a second sales channel.",
         src=[("Vuk'uzenzele, Sep 2026", "https://www.vukuzenzele.gov.za/entrepreneur-turns-r500-homeware-business")]),
    dict(name="Landa Homeware", cat="Furniture & décor", person="Silubonile Ngqandu and Njabulo Mchunu, founders", site="landahomeware.com",
         contact="find on landahomeware.com / Instagram", fit=4, sig=4, reach=3,
         signal="Online is the main sales channel; close to 100,000 Instagram followers.",
         opener="Nearly 100,000 Instagram followers with online as your main channel is a rare spot for a furniture brand.",
         src=[("Sowetan, Jun 2025", "https://www.sowetan.co.za/jobs/2025-06-24-young-couple-turn-side-hustle-to-thriving-furniture-brand/"),
              ("Vuk'uzenzele", "https://www.vukuzenzele.gov.za/carving-niche-furniture-making-start")]),
    dict(name="KwaDube Essentials", cat="Home fragrance & décor", person="Thembeka Dube, founder", site="",
         contact="find (Instagram)", fit=5, sig=5, reach=2,
         signal="Woolworths Youth Makers 2026 winner: R130k+ grant and in-store showcases.",
         opener="Congratulations on being picked for Woolworths Youth Makers 2026.",
         src=[("Bizcommunity, 2026", "https://www.bizcommunity.com/article/thembeka-dube-turns-student-hustle-into-luxury-label-397748a")]),
    dict(name="uBaliwe", cat="Handmade ceramics", person="Baliwe Sibisi, founder", site="ubaliwe.com",
         contact="find on ubaliwe.com", fit=4, sig=5, reach=2,
         signal="Woolworths Youth Makers 2026 winner.",
         opener="Congratulations on uBaliwe making Woolworths Youth Makers 2026.",
         src=[("Bizcommunity, 2026", "https://www.bizcommunity.com/article/how-love-and-belonging-inspired-ubaliwe-ceramics-620411a")]),
    dict(name="Patns by Buhle", cat="Trays & lifestyle products", person="Buhle Ramalepa, founder", site="",
         contact="find (Instagram)", fit=4, sig=5, reach=2,
         signal="Woolworths Youth Makers 2026 winner.",
         opener="Congratulations on Patns by Buhle being picked for Woolworths Youth Makers 2026.",
         src=[("Bizcommunity, Jun 2026", "https://www.bizcommunity.com/article/patns-by-buhle-shows-how-african-inspired-design-can-scale-745072a")]),
    dict(name="Mo's Crib", cat="Homeware", person="Michelle Mokone, co-founder", site="",
         contact="find (Instagram)", fit=4, sig=3, reach=2,
         signal="EWN profile Oct 2025; founder-led homeware brand.",
         opener="I came across the EWN story on how you and your sister built Mo's Crib.",
         src=[("EWN, Oct 2025", "https://ewn.co.za/2025/10/13/how-michelle-mokones-entrepreneurial-vision-became-the-homeware-brand-mos-crib")]),
    dict(name="Idayimani", cat="African luxury fashion", person="Founder (named in article)", site="",
         contact="find (Instagram)", fit=5, sig=4, reach=2,
         signal="Online store opened 2025; sells online plus weekend pop-ups; Vuk'uzenzele Feb 2026.",
         opener="I saw the Vuk'uzenzele feature on Idayimani: an online store since 2025 plus weekend pop-ups.",
         src=[("Vuk'uzenzele, Feb 2026", "https://www.vukuzenzele.gov.za/idayimani-redefining-african-luxury")]),
    dict(name="Ndilulo Activewear", cat="Activewear", person="Alutho Sentile, founder", site="",
         contact="find (Instagram)", fit=5, sig=3, reach=2,
         signal="Bizcommunity profile; founder says SA buyers are price-conscious (so every rand of ad spend counts).",
         opener="I liked the 'I Am' meaning behind Ndilulo in the Bizcommunity piece.",
         src=[("Bizcommunity", "https://www.bizcommunity.com/article/local-brand-ndilulo-activewear-bets-on-self-belief-confidence-and-community-297787a")]),
    dict(name="N3YH", cat="Eco athleisure", person="Tanja Merlo, founder", site="",
         contact="find (Instagram)", fit=4, sig=3, reach=2,
         signal="Recycled-polyester athleisure; founder interviewed by Hello Lifestyle.",
         opener="Recycled-poly athleisure is a strong story to lead an ad with.",
         src=[("Hello Lifestyle", "https://hellolifestyle.co.za/?p=67944")]),
    dict(name="House of Play", cat="Athleisure", person="Biance van Zyl, founder", site="",
         contact="find (Instagram)", fit=4, sig=2, reach=2,
         signal="Launched athleisure label in SA (Bizcommunity; older article, check it's still trading).",
         opener="I came across House of Play's launch in Bizcommunity.",
         src=[("Bizcommunity", "https://bizcommunity.co.za/article/biance-van-zyl-founder-of-house-of-play-launches-athleisure-brand-in-sa-694081a")]),
    dict(name="Kheper", cat="Plus-size athleisure", person="Founder (named in article)", site="",
         contact="find (Instagram)", fit=4, sig=1, reach=2,
         signal="Locally made athleisure for all sizes (IOL 2021; check it's still trading).",
         opener="I came across Kheper's all-sizes athleisure range.",
         src=[("IOL, 2021", "https://iol.co.za/lifestyle/style-beauty/fashion/2021-02-04-sa-athleisure-brand-kheper-launches-high-quality-activewear-for-all-sizes/")]),
    dict(name="elevè", cat="Menswear (Durban)", person="Makazole Mapimpi, founder", site="",
         contact="TikTok @elevestudiosclo (from Bona)", fit=3, sig=5, reach=3,
         signal="Launched March 2026; website went live; first 'Fall 26' collection teased. May have a team behind it.",
         opener="Congrats on elevè and getting the website live.",
         src=[("IOL, Mar 2026", "https://iol.co.za/lifestyle/style-beauty/fashion/2026-03-09-from-barefoot-to-best-dressed-makazole-mapimpi-launches-new-clothing-label-elev/"),
              ("Bona", "https://www.bona.co.za/?p=256508")]),
    dict(name="S.W.A.N.K Jozi", cat="Streetwear / sneakers", person="Lindelani Nedoboni, founder", site="",
         contact="find (Instagram)", fit=4, sig=4, reach=2,
         signal="Daily Maverick, Oct 2026: founder wants to take the brand global.",
         opener="I read the Daily Maverick piece on taking S.W.A.N.K global.",
         src=[("Daily Maverick, Oct 2026", "https://dailymaverick.co.za/article/2026-10-01-from-sneakers-to-spreadsheets-lindelani-nedobonis-swank-jozi-journey")]),
    dict(name="Wolf and Women", cat="Dog-treat subscription box", person="Kyne Lupini, founder", site="",
         contact="find on site", fit=5, sig=3, reach=2,
         signal="Monthly subscription (R135-R179 a box in an older review): one customer is worth many orders, which changes what a click is worth.",
         opener="A monthly treat box means one good customer is worth months of orders, which changes what you can afford to pay for a click.",
         price=150, price_note="a R150 monthly box",
         src=[("Bizcommunity", "https://www.bizcommunity.com/Article/196/785/176018.html"),
              ("Review with prices (older)", "https://womenstuff.co.za/wolf-women-delivers-a-months-supply-of-natural-healthy-treats-to-your-door-review")]),
    dict(name="The Dog Duchess", cat="Pet cakes & treats", person="Founder (Barbosa)", site="",
         contact="find on site", fit=4, sig=2, reach=2,
         signal="Online store was a priority from the start (Business Report, Feb 2024).",
         opener="Custom cakes for pets is a great thing to put in front of dog owners in a video ad.",
         src=[("Business Report, Feb 2024", "https://businessreport.co.za/entrepreneurs/2024-02-15-the-dog-duchess-helps-you-celebrate-your-pets-special-occasion-with-tasty-treats-and-custom-cakes")]),
    dict(name="Sadie + Jean", cat="Online fine jewellery", person="Ilana Jossel and Nikki van der Westhuizen, founders", site="",
         contact="find (Instagram)", fit=5, sig=3, reach=2,
         signal="Online-first fine jewellery since 2019; gifting season now.",
         opener="Online-first fine jewellery going into the December gifting rush.",
         src=[("The Folklore interview", "https://www.thefolklore.com/blogs/the-edit/sadie-jean-south-african-jewelry-brand-founders-interview")]),
    dict(name="Black Betty", cat="Jewellery & piercing", person="Kristin Weixelbaumer, founder", site="",
         contact="find (Instagram)", fit=4, sig=2, reach=2,
         signal="Sells online and in Johannesburg and Cape Town studios.",
         opener="I came across Black Betty through the SA Decor spotlight.",
         src=[("SA Decor", "https://www.sadecor.co.za/interior-design-blog/be-inspired/spotlight-meet-kristin-weixelbaumer-from-black-betty")]),
    dict(name="Elegânté", cat="African luxury goods", person="Noxolo Mseleku, founder", site="",
         contact="find (Instagram)", fit=3, sig=3, reach=2,
         signal="Business Report profile Sep 2025; building toward a global luxury house.",
         opener="I read the Business Report piece on building Elegânté into a house of African luxury.",
         src=[("Business Report, Sep 2025", "https://iol.co.za/business-report/entrepreneurs/2025-09-14-from-architecture-dreams-to-african-luxury-the-journey-of-elegnts-noxolo-mseleku/")]),
    dict(name="BeachCult", cat="Swimwear (Cape Town)", person="Joanna Hedley, founder", site="beachcult.co.za",
         contact="hello@beachcult.co.za (listed on their own FAQ page)", email="hello@beachcult.co.za", fit=4, sig=4, reach=4,
         signal="Swim season now; own online shop plus a V&A Waterfront boutique.",
         opener="Swim season's here, which is when a good BeachCult ad earns the most.",
         src=[("SA Fashion Week", "https://www.safashionweek.co.za/beachcult"),
              ("BeachCult FAQ (email)", "https://beachcult.co.za/pages/faqs")]),
    dict(name="Swimma", cat="Swim caps for big hair", person="Nomvuyo Treffers, founder", site="swimma.co.za",
         contact="orders@swimma.co.za (listed on their own contact page)", email="orders@swimma.co.za", fit=5, sig=4, reach=4,
         signal="Swim season now; a product that solves a very visual problem (great for short video ads).",
         opener="Swim caps that actually fit big hair is one of the clearest 'show, don't tell' products for a short video ad.",
         src=[("How We Made It In Africa", "https://www.howwemadeitinafrica.com/p/swimming-caps-for-big-hair-entrepreneur-identifies-untapped-opportunit"),
              ("Swimma contact page (email)", "https://swimma.co.za/wp3/contact-us-2/")]),
    dict(name="Cosmos and Co", cat="Swimwear & lingerie", person="Stefani Mouskides, founder", site="cosmosandco.co.za",
         contact="find on cosmosandco.co.za", fit=4, sig=3, reach=3,
         signal="Launched online; swim season now.",
         opener="With swim season here, I came across Cosmos and Co.",
         src=[("The Citizen", "https://citizen.co.za/lifestyle/swimwear-and-lingerie-entrepreneur-realises-her-dream")]),
    dict(name="Surf Sense", cat="Swimwear (St Francis Bay)", person="Shelley Rankin, owner", site="",
         contact="find (site / Instagram)", fit=4, sig=3, reach=2,
         signal="Strong online presence, sells nationally and abroad; swim season now.",
         opener="I read how Surf Sense went from St Francis Bay to selling worldwide.",
         src=[("The Citizen", "https://www.citizen.co.za/lifestyle/surf-sense-goes-global")]),
    dict(name="Cape Coffee Beans", cat="Online coffee (Cape Town)", person="Founder (ex e-commerce)", site="capecoffeebeans.co.za",
         contact="find on capecoffeebeans.co.za", fit=4, sig=3, reach=3,
         signal="Online-first coffee shop on Shopify; Christmas gifting season.",
         opener="Coffee is a great repeat-order product, so one new customer from an ad is worth far more than the first bag.",
         src=[("Shopify success story", "https://www.shopify.com.au/success-stories/cape-coffee-beans")]),
    dict(name="Xylo Coffee", cat="Wood-fired coffee roastery (Garden Route)", person="Jannie and Louisa, owners", site="",
         contact="find (site / Instagram)", fit=4, sig=2, reach=2,
         signal="Small roastery with a distinctive story (wood-fired roaster).",
         opener="A wood-fired roaster is the kind of thing people stop scrolling for.",
         src=[("Magazine.coffee", "https://magazine.coffee/blog/9/7128/discover-great-coffee-xylo-the-homestead-blend")]),
    dict(name="Makoti Premium Rooibos", cat="Rooibos tea", person="Natasha Zantsi, founder", site="",
         contact="find (Instagram)", fit=4, sig=5, reach=2,
         signal="Featured by Food For Mzansi in December 2026.",
         opener="I saw the Food For Mzansi feature on Makoti this month.",
         src=[("Food For Mzansi, Dec 2026", "https://www.foodformzansi.co.za/makoti-premium-rooibos-zantsi-brews-heritage-love-and-wellness")]),
    dict(name="Mavusana Premium Rooibos", cat="Rooibos tea (Stellenbosch)", person="Vusi Mokoena, founder", site="",
         contact="find (Instagram)", fit=4, sig=2, reach=2,
         signal="Takes orders online; premium product at an everyday price.",
         opener="I came across Mavusana and the idea of premium rooibos at an everyday price.",
         src=[("Found via web search (article not opened)", "https://www.dailymaverick.co.za/article/2025-05-05-rooibos-espresso-and-a-splash-of-hope-a-cup-of-business-inspiration")]),
    dict(name="Fairest Cape Tea Company", cat="Rooibos tea", person="Kissila, co-founder", site="",
         contact="find (site / Faire)", fit=3, sig=2, reach=2,
         signal="Small rooibos brand (wholesale listing on Faire).",
         opener="I came across Fairest Cape's rooibos range.",
         src=[("Faire listing", "https://www.faire.com/brand/b_7u5cfj37sn")]),
    dict(name="MomCareCo", cat="Natural skincare", person="Sibongile Swakamisa, founder", site="",
         contact="find (site / Instagram)", fit=5, sig=4, reach=2,
         signal="BusinessDay Mar 2026: sells mostly online (own store and Takealot), growing into teens, first hotel deal.",
         opener="I read the BusinessDay piece on MomCareCo growing from your garage into the teen market.",
         src=[("BusinessDay, Mar 2026", "https://www.businessday.co.za/business-times/2026-03-21-sa-moms-natural-skincare-brand-eyes-global-expansion/")]),
    dict(name="Ubuntu Baba", cat="Baby carriers", person="Founders (WooCommerce story)", site="",
         contact="find on site", fit=4, sig=1, reach=2,
         signal="Online-first baby carriers (WooCommerce case study; older).",
         opener="I came across Ubuntu Baba through WooCommerce's story on you.",
         src=[("WooCommerce", "https://woocommerce.com/2016/10/ubuntu-baba-woocommerce-story/")]),
    dict(name="NoolaBaby", cat="Strollers (online)", person="Tatum Billson, founder", site="",
         contact="find on site", fit=4, sig=2, reach=2,
         signal="Online stroller retailer (Lionesses of Africa 2022).",
         opener="I read your startup story on Lionesses of Africa.",
         src=[("Lionesses of Africa, 2022", "https://www.lionessesofafrica.com/blog/2022/5/1/startup-story-of-tatum-billson")]),
    dict(name="Bunga Bunga Hot Sauce", cat="Hot sauce (Cape Town)", person="Zainab Radebe, founder", site="",
         contact="find (site looks like a template: verify)", fit=4, sig=2, reach=1,
         signal="Small-batch sauce with an online shop (site may be a template: check it's real).",
         opener="Hot sauce is one of the best products for a reaction video ad.",
         src=[("Brand site (template?)", "https://bbhs.ensiglo.com/")]),
    dict(name="Johnny Hexburg Hot Sauce", cat="Hot sauce", person="Derek and Marihett, owners", site="",
         contact="find (site)", fit=4, sig=2, reach=2,
         signal="Husband-and-wife team selling online in SA and the UK from home.",
         opener="Selling sauce in SA and the UK from home is no small thing.",
         src=[("Found via web search (article not opened)", "https://foodandhome.co.za/?p=61865")]),
    dict(name="Pappa se Tottie", cat="Hot sauce", person="Shannon Britz, chef & founder", site="",
         contact="find (Instagram)", fit=3, sig=4, reach=2,
         signal="Saturday Star feature, May 2026; online shop not confirmed.",
         opener="I enjoyed the Saturday Star story behind Pappa se Tottie.",
         src=[("Saturday Star, May 2026", "https://iol.co.za/saturday-star/2026-05-16-when-dad-jokes-bite-back-the-story-behind-pappa-se-tottie-hot-sauce/")]),
    dict(name="Soweto Hot Sauce", cat="Hot sauce (Soweto)", person="Carmen Graham, founder (Soweto Spice Company)", site="",
         contact="find (Instagram)", fit=3, sig=2, reach=2,
         signal="Made in Orlando West since 2016; online shop not confirmed.",
         opener="I came across Soweto Hot Sauce and the Orlando West story behind it.",
         src=[("Found via web search (article not opened)", "https://www.vukuzenzele.gov.za/african-inspired-sauces-tantalise-taste-buds")]),
    dict(name="SarHap Hair Line", cat="Wigs (R1,800-R7,000)", person="Sarah Ibeabuchi, founder", site="",
         contact="find (Instagram)", fit=4, sig=3, reach=2,
         signal="Street stall in 2019 to an online store selling across SA; high price means each sale can carry a bigger ad cost.",
         opener="Going from a street stall in 2019 to selling wigs online across South Africa is a big jump.",
         price=1800, price_note="a R1,800 wig",
         src=[("Found via web search (article not opened)", "https://www.yoco.com/za/blog/?p=1574")]),
    dict(name="Honey Comb Hair", cat="Hair", person="Pamela Mtanga, founder", site="",
         contact="find (Instagram)", fit=3, sig=3, reach=2,
         signal="Brand relaunch (Sunday Tribune).",
         opener="I saw the Honey Comb Hair relaunch.",
         src=[("Sunday Tribune", "https://m.motoring.co.za/sunday-tribune/lifestyle/pamela-mtanga-whips-her-hair-back-and-forth-with-hair-brand-relaunch-addf78e1-e8fa-41f5-b200-dac5d0d8bb8f")]),
    dict(name="Shara Hair", cat="Hair", person="Owner (business profile)", site="sharahair.co.za",
         contact="find on sharahair.co.za", fit=4, sig=3, reach=3,
         signal="Launched an online store; an app is planned.",
         opener="I saw Shara Hair's online store and the plan for an app.",
         src=[("Shara Hair business profile (PDF)", "https://cdn.shopify.com/s/files/1/0517/0780/5855/files/Shara_Hair_Business_Profile.pdf")]),
    dict(name="Jekyll and Hide", cat="Leather bags", person="Bernard Bultemeier, founder", site="",
         contact="find (site)", fit=3, sig=2, reach=2,
         signal="Full range sold through its own online store; established brand.",
         opener="I came across Jekyll and Hide's online store.",
         src=[("Found via web search (article not opened)", "https://www.bizcommunity.com/Article/196/462/181458.html")]),
    dict(name="Safriq Crafts", cat="Leather bags", person="Sheila, director", site="safriq-crafts.shopstar.co.za",
         contact="find on safriq-crafts.shopstar.co.za", fit=4, sig=2, reach=3,
         signal="Online-only handmade leather bags since 2017.",
         opener="I came across Safriq's handmade leather bags.",
         src=[("Safriq online store", "https://safriq-crafts.shopstar.co.za/")]),
    dict(name="St Reign", cat="Handmade bags (Durban)", person="Samkelisiwe Mhlongo-Setshedi, founder", site="",
         contact="find (Instagram)", fit=3, sig=2, reach=2,
         signal="Made to order in small batches.",
         opener="I came across St Reign in the twyg directory.",
         src=[("twyg directory", "https://twyg.co.za/directory/st-reign/")]),
    dict(name="Inga Atelier", cat="Luxury leather bags (Johannesburg)", person="Inga Gubeka, founder", site="",
         contact="find (Instagram)", fit=3, sig=2, reach=2,
         signal="Locally made luxury bags competing with global brands; online store not confirmed.",
         opener="I read how Inga Atelier wants to take on the global luxury brands.",
         src=[("The Citizen", "https://www.citizen.co.za/lifestyle/fashion-and-beauty/leather-inga-africa-competes-against-global-brands/")]),
    dict(name="Uzuria Scents of Africa", cat="Soy candles", person="Founder (2015)", site="",
         contact="find on site", fit=4, sig=2, reach=2,
         signal="Handmade candles with an online store since 2015; gifting season.",
         opener="I came across Uzuria's candles going into the gifting season.",
         src=[("SA Decor spotlight", "https://www.sadecor.co.za/?p=58841")]),
    dict(name="Ostibel Africa", cat="Candles", person="Lebitso Ramphore, founder", site="ostibel.africa",
         contact="find on ostibel.africa", fit=4, sig=2, reach=3,
         signal="Seasonal limited-edition ranges sold on its own site.",
         opener="I saw Ostibel's seasonal candle ranges.",
         src=[("Lionesses of Africa", "https://www.lionessesofafrica.com/blog/2021/12/19/lioness-launch-ostibel-africa-launches-new-limited-edition-range-of-seasonal-candles")]),
    dict(name="Mo and K Essence", cat="Home fragrance (Sandton)", person="Mother-and-daughter owners", site="",
         contact="find (Sandton Tourism listing)", fit=3, sig=1, reach=2,
         signal="Orders online through its site.",
         opener="I came across Mo and K Essence through Sandton Tourism.",
         src=[("Sandton Tourism", "https://www.sandtontourism.com/members/members-listing/mo-and-k-essence/")]),
    dict(name="Amanda Jayne Candles", cat="Soy candles (Cape Town)", person="Amanda Jayne, founder", site="amandajaynecandles.com",
         contact="find on amandajaynecandles.com", fit=2, sig=2, reach=3,
         signal="In Woolworths, ARC and Yuppiechef (R219-R439); has used a marketing agency before, so lower fit.",
         opener="I see Amanda Jayne candles in Woolworths, ARC and Yuppiechef.",
         price=439, price_note="a R439 glass candle",
         src=[("Woolworths listing", "https://www.woolworths.co.za/prod/Beauty/Amanda-Jayne/Candles/Amanda-Jayne-Fresh-Zest-Glass-Candle/_/A-506013160"),
              ("Fairlady 2021", "https://www.pressreader.com/south-africa/fairlady/20211101/282033330382456")]),
    dict(name="Native Decor", cat="Décor", person="Vusani Ravele, founder", site="",
         contact="find on site", fit=3, sig=2, reach=2,
         signal="First Shark Tank SA deal; sells nationwide through its online store.",
         opener="I remember Native Decor as the first Shark Tank SA deal.",
         src=[("Daily Investor", "https://dailyinvestor.com/south-africa/1991/south-african-shark-tank-investments-and-where-these-companies-are-today/")]),
    dict(name="Itchy Feet (Creative Doormats)", cat="Doormats & home", person="Founders (Shark Tank SA)", site="",
         contact="find on site", fit=4, sig=3, reach=2,
         signal="Rebranding from Creative Doormats to Itchy Feet: a rebrand needs new ads.",
         opener="I saw Creative Doormats is becoming Itchy Feet. A rebrand is a good moment for fresh ads.",
         src=[("Daily Investor", "https://dailyinvestor.com/south-africa/1991/south-african-shark-tank-investments-and-where-these-companies-are-today/")]),
    dict(name="One of Each", cat="Bags, apparel, décor", person="Founders (Shark Tank SA)", site="",
         contact="find on site", fit=3, sig=2, reach=2,
         signal="Shark Tank SA alumni selling through its online store.",
         opener="I came across One of Each through the Shark Tank SA follow-up.",
         src=[("Daily Investor", "https://dailyinvestor.com/south-africa/1991/south-african-shark-tank-investments-and-where-these-companies-are-today/")]),
    dict(name="Afrolecia", cat="Haircare", person="Founder", site="",
         contact="find (Instagram)", fit=4, sig=3, reach=2,
         signal="Local haircare brand gaining interest abroad (2025).",
         opener="I saw Afrolecia is getting interest from outside South Africa.",
         src=[("Press Portal, 2025", "https://pressportal.co.za/stream/story/c5eff84a4a7c2026-20250219.html")]),
]

EXCLUDED = ["Fundamentals Skincare", "Silki", "Hluma Kids", "Masodi Organics", "TITAN Nutrition", "Jenam Online",
            "Live Smart Nutrition", "NUTRITECH", "Suki Suki Naturals", "Laud Beauty", "Naturals Beauty", "Nilotiqa",
            "iNtombi", "Yanda Cosmetics"]


def score(l):
    return round((l["fit"] * 0.40 + l["sig"] * 0.35 + l["reach"] * 0.25) / 5 * 100)


def numbers_line(l):
    """A worked example. Only uses a real price where one was found; otherwise a clearly hypothetical product."""
    if l.get("price"):
        p = l["price"]; cost = round(p * 0.4); cpc = 4
        need = cpc / (p - cost); one_in = round(1 / need)
        return (f"Quick example with {l['price_note']}: if it costs you about R{cost:,} to make and send, and a click costs "
                f"about R{cpc}, about 1 in {one_in} people who click has to buy before the ad pays for itself.")
    return ("Quick example: a R400 product that costs R160 to make and send, with clicks at R4, needs 1 in 60 people "
            "who click to buy before the ad pays for itself. Most small brands never check that number.")


def message(l):
    return (f"Hi,\n\n{l['opener']}\n\n"
            "I'm Job from AdMathPro. I help South African brands work out whether an ad will make money before they spend on it.\n\n"
            f"{numbers_line(l)}\n\n"
            "Want me to run your real numbers for one product? Send me the price, what it costs you and roughly what you pay per click, "
            "and I'll send back your break-even figures. Free, no catch.\n\n"
            "If you'd rather I didn't message again, just say so and I won't.\n"
            f"Job Kgope · AdMathPro · WhatsApp {WA}")


def links(l):
    q = urllib.parse.quote(l["name"])
    out = {"adlib": f"https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=ZA&q={q}&search_type=keyword_unordered",
           "insta": f"https://www.google.com/search?q={urllib.parse.quote(l['name'] + ' site:instagram.com')}"}
    if l["site"]:
        out["site"] = "https://" + l["site"]
    if l.get("wa"):
        out["wa"] = f"https://wa.me/{l['wa']}?text=" + urllib.parse.quote(l["msg"].replace("\u00a0", " "))
    if l.get("ig"):
        out["ig"] = f"https://ig.me/m/{l['ig']}"
    if l.get("email"):
        body = l["msg"].replace("\u00a0", " ").replace("\nJob Kgope", "\n\nJob Kgope")
        out["email"] = (f"mailto:{l['email']}?subject=" + urllib.parse.quote(f"Your break-even numbers, {l['name']}")
                        + "&body=" + urllib.parse.quote(body))
    return out


rows = sorted(LEADS, key=lambda l: (-score(l), l["name"]))
for i, l in enumerate(rows, 1):
    l["rank"], l["score"], l["msg"] = i, score(l), message(l)
    l["links"] = links(l)
assert len(rows) == 50, len(rows)
assert not any(l["name"] in EXCLUDED for l in rows)

# ---------- CSV / XLSX ----------
cols = ["rank", "score", "name", "cat", "person", "site", "contact", "signal", "fit", "sig", "reach", "sources", "ad_library", "message", "status"]
def flat(l):
    return dict(rank=l["rank"], score=l["score"], name=l["name"], cat=l["cat"], person=l["person"], site=l["site"],
                contact=l["contact"], signal=l["signal"], fit=l["fit"], sig=l["sig"], reach=l["reach"],
                sources=" | ".join(f"{a}: {b}" for a, b in l["src"]), ad_library=l["links"]["adlib"], message=l["msg"],
                status="Researched")
with open(HERE / "leads.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader(); [w.writerow(flat(l)) for l in rows]

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
wb = Workbook(); ws = wb.active; ws.title = "Leads"
heads = ["#", "Score", "Brand", "Category", "Person", "Website", "Contact (verify)", "Why now", "Fit", "Signal", "Reach",
         "Sources", "Meta Ad Library", "Message to send", "Status"]
ws.append(heads)
for l in rows:
    ws.append([flat(l)[c] for c in cols])
for c in ws[1]:
    c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="0F172A")
for col, wdt in zip("ABCDEFGHIJKLMNO", [4, 7, 24, 26, 28, 24, 30, 50, 5, 7, 6, 50, 30, 70, 12]):
    ws.column_dimensions[col].width = wdt
for row in ws.iter_rows(min_row=2):
    for c in row:
        c.alignment = Alignment(wrap_text=True, vertical="top")
ws.freeze_panes = "C2"
ws2 = wb.create_sheet("Do not contact")
ws2.append(["Brand", "Why"])
for b in EXCLUDED:
    ws2.append([b, "Already in the Rehearsal Lab pipeline: one approach per business (POPIA)"])
ws2.column_dimensions["A"].width = 26; ws2.column_dimensions["B"].width = 70
wb.save(HERE / "leads.xlsx")

# ---------- HTML ----------
e = html.escape
cards = []
for l in rows:
    lk = l["links"]
    site = f'<a href="{e(lk["site"])}" target="_blank" rel="noopener">{e(l["site"])}</a>' if "site" in lk else "<span class=muted>no website found</span>"
    srcs = " · ".join(f'<a href="{e(u)}" target="_blank" rel="noopener">{e(a)}</a>' for a, u in l["src"])
    cards.append(f"""
<article class="lead" id="l{l['rank']}">
  <div class="head"><span class="rank">{l['rank']}</span><div><h2>{e(l['name'])}</h2><p class="cat">{e(l['cat'])}</p></div><span class="score">{l['score']}</span></div>
  <p class="why">{e(l['signal'])}</p>
  <dl>
    <dt>Person</dt><dd>{e(l['person'])}</dd>
    <dt>Website</dt><dd>{site}</dd>
    <dt>Contact</dt><dd>{e(l['contact'])} <span class="muted">{'(from their own website)' if l.get('email') else '(not verified)'}</span></dd>
    <dt>Scores</dt><dd>Fit {l['fit']} · Signal {l['sig']} · Reach {l['reach']}</dd>
    <dt>Source</dt><dd>{srcs}</dd>
  </dl>
  <div class="acts">
    {f'<a class="send" href="{e(lk["wa"])}" target="_blank" rel="noopener">Send on WhatsApp</a>' if "wa" in lk else ""}
    {f'<a class="send" href="{e(lk["ig"])}" target="_blank" rel="noopener">Open Instagram DM</a>' if "ig" in lk else ""}
    {f'<a class="send" href="{e(lk["email"])}">Send email</a>' if "email" in lk else ""}
    <a href="{e(lk['adlib'])}" target="_blank" rel="noopener">Check their ads</a>
    <a href="{e(lk['insta'])}" target="_blank" rel="noopener">Find Instagram</a>
  </div>
  <details><summary>Message</summary><pre>{e(l['msg'])}</pre><button type="button" data-copy="l{l['rank']}">Copy message</button></details>
</article>""")

page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>AdMathPro: 50 leads (11 Dec 2026)</title>
<style>
@font-face {{ font-family: "Archivo AMP"; src: url("../fonts/archivo.woff2") format("woff2"); font-weight: 100 900; font-stretch: 62% 125%; }}
:root {{ --slate:#0f172a; --rule:#334155; --text:#e2e8f0; --muted:#94a3b8; --cyan:#38bdf8; --green:#22c55e; --paper:#e9eef4; }}
* {{ box-sizing:border-box; }}
body {{ margin:0; background:var(--slate); color:var(--text); font-family:"Archivo AMP",-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; line-height:1.5; font-variant-numeric:tabular-nums; }}
a {{ color:var(--cyan); }}
.wrap {{ max-width:860px; margin:0 auto; padding:24px 18px 64px; }}
h1 {{ font-stretch:115%; font-weight:850; font-size:clamp(2rem,8vw,3.4rem); line-height:.95; color:#fff; margin:8px 0 14px; letter-spacing:-.02em; }}
.intro p {{ margin:0 0 10px; color:#cbd5e1; max-width:40em; }}
.steps {{ background:var(--paper); color:var(--slate); border-radius:4px; padding:18px 20px; margin:22px 0 8px; }}
.steps h2 {{ margin:0 0 8px; font-stretch:110%; font-size:1.15rem; }}
.steps ol {{ margin:0; padding-left:20px; }} .steps li {{ margin:4px 0; }}
.steps a {{ color:#0369a1; }}
.lead {{ border-top:1px solid var(--rule); padding:22px 0; }}
.head {{ display:grid; grid-template-columns:38px 1fr auto; gap:10px; align-items:baseline; }}
.rank {{ font-stretch:75%; font-weight:850; font-size:1.6rem; color:var(--muted); }}
.score {{ font-stretch:72%; font-weight:900; font-size:1.8rem; color:#fff; }}
h2 {{ margin:0; font-stretch:108%; font-weight:800; font-size:1.3rem; color:#fff; }}
.cat {{ margin:0; color:var(--muted); font-size:.92rem; }}
.why {{ margin:10px 0 8px 48px; color:#fff; }}
dl {{ display:grid; grid-template-columns:74px 1fr; gap:4px 10px; margin:0 0 10px 48px; font-size:.93rem; }}
dt {{ color:var(--muted); }} dd {{ margin:0; overflow-wrap:anywhere; }}
.muted {{ color:var(--muted); }}
.acts {{ margin-left:48px; display:flex; gap:18px; flex-wrap:wrap; align-items:center; font-weight:700; }}
.send {{ background:var(--green); color:#052e16; text-decoration:none; padding:8px 14px; border-radius:6px; }}
details {{ margin:12px 0 0 48px; }}
summary {{ cursor:pointer; font-weight:700; color:#fff; }}
pre {{ white-space:pre-wrap; font:inherit; font-size:.95rem; background:var(--paper); color:var(--slate); padding:14px; border-radius:4px; margin:10px 0; }}
button {{ font:inherit; font-weight:800; background:var(--green); color:#052e16; border:0; border-radius:6px; padding:10px 16px; cursor:pointer; }}
@media (max-width:520px) {{ .why, dl, .acts, details {{ margin-left:0; }} }}
</style></head><body><div class="wrap">
<p class="muted">AdMathPro · researched 11 December 2026</p>
<h1>50 brands to message</h1>
<div class="intro">
<p>Owner-run South African brands that sell online, ranked by fit, what's happening for them now, and how easy they are to reach.
Score out of 100. Every fact came from a web search and is linked under Source. I couldn't open brand websites or the Meta Ad Library from my side, so check before you send.</p>
<p>The 14 brands already in your Rehearsal Lab pipeline (Silki, Masodi, Laud, Suki Suki and the rest) are left out on purpose: one approach per business.</p>
</div>
<div class="steps"><h2>How to work this list</h2><ol>
<li>Do 10 a day, top down.</li>
<li>Tap <b>Check their ads</b>. If they're running ads right now, message them first: they're already spending and will feel the maths.</li>
<li>Tap <b>Find Instagram</b>, check they're still trading, and send the message as a DM (or email if their site lists one). One channel only.</li>
<li>Don't follow up if they don't reply. After 5 working days, mark them closed.</li>
<li>Track it in the spreadsheet (leads.xlsx), Status column.</li>
</ol></div>
{''.join(cards)}
</div>
<script>
document.querySelectorAll('[data-copy]').forEach(function (b) {{
  b.addEventListener('click', function () {{
    var t = document.querySelector('#' + b.dataset.copy + ' pre').textContent;
    navigator.clipboard.writeText(t).then(function () {{ b.textContent = 'Copied'; setTimeout(function () {{ b.textContent = 'Copy message'; }}, 1500); }});
  }});
}});
</script>
</body></html>"""
(HERE / "leads.html").write_text(page, encoding="utf-8")
json.dump([{k: v for k, v in l.items()} for l in rows], open(HERE / "leads.json", "w"), indent=1, ensure_ascii=False)
print("built", len(rows), "leads; top 10:")
for l in rows[:10]:
    print(f"{l['rank']:>2} {l['score']:>3} {l['name']}")

"""Point 5c: hand labels of the most frequent link domains (annotator: Claude Code, LLM).

Labelled from the domain name, two example URLs and general knowledge only — **no site was
opened** (project rule). Covers the 300 most frequent crypto domains (95% of crypto web
links) and the 400 most frequent conspiracy domains (89%). To be reviewed by the team
(decision 2026-12-01); reported in the paper as LLM labels.

``CATEGORY``: one category per domain (both arms).
``SUSPICIOUS``: crypto arm only, ``suspicious`` / ``legit`` / ``unclear``. Domains not listed
take the default of their category (``SUSPICIOUS_DEFAULT``). Labels of point 5a
(``domains_to_label.csv``, column ``label_b``) win over both.

Some "domains" are fragments cut by the dump (``e.com`` = youtube.com, ``it.ly`` = bit.ly):
they are labelled as what they are cut from.
"""

from __future__ import annotations

_C: dict[str, str] = {
    # --- social media (mainstream) ---
    "social": """x.com twitter.com t.co fxtwitter.com fixupx.com vxtwitter.com xfxtwitter.com fixvx.com
        twimg.com instagram.com ddinstagram.com facebook.com fb.watch ok.com tiktok.com reddit.com redd.it
        linkedin.com threads.com bsky.app vk.com snapchat.com threadreaderapp.com mastodon.social""",
    # --- alternative social platforms (alt-tech) ---
    "social_alt": "truthsocial.com gab.com gettr.com minds.com bastyon.com locals.com 4chan.org steemit.com",
    # --- video / audio (mainstream) ---
    "video": """youtube.com youtu.be e.com ube.com be.com ytimg.com twitch.tv dailymotion.com kick.com
        streamyard.com crowdcast.io spotify.com podhome.fm suno.com""",
    # --- alternative video platforms and alt-media TV ---
    "video_alt": """rumble.com bitchute.com odysee.com see.com brighteon.com rokfin.com crowdbunker.com
        kla.tv auf1.tv eldiestro.tv bittel.tv kulturstudio.tv schiffmann.tv burrowtv.com ninoscorner.tv
        zeeemedia.com mg.show""",
    # --- messaging / meetings ---
    "messaging": """discord.gg discord.com whatsapp.com wa.me zoom.us telegram.org viber.com signal.group
        max.ru luma.com""",
    # --- news (mainstream, incl. crypto trade press) ---
    "news": """cointelegraph.com coindesk.com theblock.co coingape.com cryptobriefing.com cryptoslate.com
        u.today btctimes.com incrypted.com finextra.com nikkei.com ct.com reuters.com reut.rs bloomberg.com
        cnbc.com yahoo.com bbc.com bbc.co.uk bbc.in msn.com theguardian.com foxnews.com nypost.com
        dailymail.com mol.im gbnews.com bild.de welt.de pcwelt.de kyivpost.com nytimes.com
        berliner-zeitung.de sky.com cnn.com dw.com thetimes.com nzherald.co.nz apnews.com aljazeera.com
        telegraph.co.uk elespanol.com eldebate.com okdiario.com elmundo.es tagesschau.de infobae.com
        nbcnews.com cbsnews.com wsj.com euronews.com abc.es washingtonpost.com express.co.uk abcnews.com
        newstatesman.com n-tv.de focus.de independent.co.uk thesun.co.uk itv.com france24.com lbc.co.uk
        elconfidencial.com heute.at spiegel.de 20minutos.es newsweek.com abc.net.au t-online.de
        mako.co.il ctvnews.ca rtve.es straitstimes.com politico.com ynet.co.il timesofisrael.com
        jpost.com cbc.ca elpais.com poder360.com.br larazon.es libertaddigital.com axios.com ft.com
        standard.co.uk rnz.co.nz tmz.com futurism.com insiderpaper.com standard.rs stranaua.media
        tv2000.co.il qq.com trib.al theobjective.com pleno.news""",
    # --- alternative / hyperpartisan / conspiracy media ---
    "news_alt": """thegatewaypundit.com naturalnews.com ejercitoremanente.com tkp.at ceforce.center
        head-post.com zerohedge.com expose-news.com qagg.news qalerts.app qalerts.net operationq.pub
        eurekaq.org justthenews.com timothycharlesholmseth.com connecticutcentinal.com uncutnews.ch
        andweknow.com klartext-rheinmain.de nachdenkseiten.de freewiki.eu report24.news
        tartariabritannica.com disclose.tv lareconquista.org eldiestro.info theconservativetreehouse.com
        totaldisclosure.net mundooculto.es epochtimes.de theepochtimes.com globalresearch.ca noticer.news
        unzensiert.ru newstreason.com amg-news.com thepostmillennial.com joehoft.com conservativebrief.com
        breitbart.com dailywire.com revolver.news realrawnews.com rrdailyblog.com apolut.net
        kontrafunk.radio lifesitenews.com thefocalpoints.com cienciaysaludnatural.com compact-online.de
        transition-news.org reitschuster.de alexander-wallasch.de sciencefiles.org manova.news
        fassadenkratzer.de norberthaering.de multipolar-magazin.de anti-spiegel.ru
        ostdeutscheallgemeine.com journalistenwatch.com armstrongeconomics.com indikativ.jetzt
        thefederalist.com mpr21.info die-heimat.de planetactus.com vigilantfox.com igilantfox.com
        contraperiodismomatrix.com herihoot.com thenetherlandscase.com notaxforwar.com adelanteespana.com
        druschbafm.com awakening365.com alliesofhumanity.org swaruu.org medicalmedium.com
        oldworldexplorers.com mettlehistory.co.uk hotgovernment.com richdoespolitics.com thenglishman.com
        thelightpaper.co.uk prometheanaction.com festivalnuovaumanita.com uk-channel.co.uk gaceta.es
        exxpress.at nius.de tichyseinblick.de apollo-news.net jungefreiheit.de jornaldacidadeonline.com.br
        revistaoeste.com claudiodantas.com.br horabrasilia.com.br digburrow.com toolong.news
        cat.welt marionawfal.com roundtable.club riponrabbithole.com mhwc.co.uk nicpuckrin.com
        reghartley.uk elizipori.co.il pokretzaodbranukosovaimetohije.rs""",
    # --- state media (Russia, Hezbollah) ---
    "state_media": "de-rtnews.com de-rt.com actualidad-rt.com esrt.space almanar.com.lb",
    # --- government / institutions ---
    "government": """whitehouse.gov justice.gov america.gov senate.gov war.gov gov.uk parliament.uk gob.es
        europa.eu un.org who.int supremecourt.gov idf.il president.gov.ua mid.ru""",
    # --- science, reference, archives ---
    "reference": """wikipedia.org wikisource.org archive.org archive.ph archive.is nih.gov jamanetwork.com
        nature.com nejm.org thelancet.com sciencedirect.com researchgate.net oup.com imdb.com fandom.com
        opendata.aws feedback.org scribd.com deepstatemap.live deepstateua.com""",
    # --- religious sites ---
    "religious": """bible.com biblegateway.com kingjamesbibleonline.org vaticannews.va chabadpedia.co.il
        holylandradio.com fides.org jubileemedia.com""",
    # --- blogs and newsletters ---
    "blog": """substack.com substackcdn.com medium.com teletype.in telegra.ph wordpress.com blogspot.com""",
    # --- donations, crowdfunding, paid subscriptions ---
    "donation": """buymeacoffee.com patreon.com ko-fi.com givesendgo.com paypal.com paypal.me gofund.me
        gofundme.com justgiving.com subscribestar.com monobank.ua novara.media novaramedia.com
        dogstrust.org.uk""",
    # --- shops, merchandise, affiliate offers ---
    "shop": """amazon.com amazon.de amzn.to a.co fenbenlab.com heilnatura.de freeearthstore.com
        flat-earth-shop.com itemorder.com myspreadshop.co.uk teespring.com creator-spring.com
        rebootprivacy.com planetadelibros.com lovecommanectar.co vintagelifestyleusa.com
        richardcornock.co.uk formula1.com isrefer.com piavpn.com nordvpn.com tallymoney.com
        lotuseaters.com tyt.com easypeasymethod.org liibro.com cnews.link andythegabbycabby.com
        agricontract.com""",
    # --- crypto: centralised exchanges ---
    "exchange": """mexc.com mexc.co binance.com weex.com weex.tech gate.com gate.io gatedex.com kucoin.com
        bitget.com bybit.com htx.com okx.com bingx.com mgbx.com xrocket.exchange biconomy.com
        bbiconomy.com wazirx.com poloniex.com blofin.com dex-trade.com phemex.com coinstore.com
        bitkub.com weed.com tovest.com mecp2p.com scandic.trade binibit.com whitebird.io""",
    # --- crypto: trading terminals, trading bots ---
    "trading_tool": """gmgn.ai axiom.trade padre.gg tinyastro.io defined.fi vyper.trade bullx.io trojan.com
        rick.bot basedbot.app bubblebuybot.com whalebot.co cointrendzbot.com 3commas.io chimpx.ai
        fomo.family otcdesks.cash usepaid.app""",
    # --- crypto: wallets, DEXs, launchpads, DeFi apps ---
    "defi_wallet": """trustwallet.com metamask.io guarda.com uniswap.org raydium.io jup.ag pump.fun ston.fi
        kyberswap.com curve.finance 1inch.com lobstr.co xchain.io xcp.fun junoswap.trade flap.sh
        stonkfun.xyz doppler.lol slide.fun slidefun.app ponsfamily.com catapult.trade lighter.xyz
        jumper.xyz flpp.io hedger.one scopuly.com send.tg cr.bot split.tg wanlend.finance zns.bio""",
    # --- crypto: explorers, market data, audits, prediction markets ---
    "crypto_data": """dexscreener.com solscan.io bscscan.com etherscan.io coingecko.com coinmarketcap.com
        tradingview.com certik.com jito.wtf robinscan.io rh-scan.com kubscan.com blockscout.com
        basescan.org zecstats.org coinsult.net coindar.org polymarket.com""",
    # --- crypto: project / token sites, games, forums ---
    "crypto_project": """chaingpt.org gt-protocol.io cancore.io cctools.network agentaicash.com
        alphaomegacoin.com powerx.one retium.org docs.retiu qie.digital lithosphere.network
        zcashcommunity.com zeczcash.com superintelligence.io fetch.ai coti.io aitech.io ankr.com ont.io
        stellar.org scandiccoin.dev whitelist1.media oofcity.io meunicorn.net cryptoiz.org crypgpt.ai
        talk.markets oldenera.io roachracingclub.com rollercoin.com getgrass.io onvoyage.ai
        simplechain.com sweep.finance carrd.co coinbureau.com financebureau.com 18api.com
        railway.app mec.me sneket.com thevse.io""",
    # --- crypto: quest / airdrop / bounty platforms ---
    "crypto_quest": "galxe.com zealy.io gleam.io superteam.fun",
    # --- "earn" schemes: task platforms, HYIP, cloud mining, invite-code apps ---
    "earn_scheme": """hiltonratedhotels.cc dasad.io limercoin.com tpcash.site yieldcore.app 25days.ink
        blnova.cc forumcapitalltd.com primeforumltd.com vi333fi.ink trx.bot rx.bot noarafacai.top
        superpowerai.org werai.org zigquant.sbs nbecp27.com oneworld.fyi bighuw.com mie63de.com
        niuke6ed.com 567x.fyi q30.ink rsalcompanys.com rimatch.ltd uppay.in tronedge.live izud76.com
        uxnh06.com qkun66.com selfmining.org bnx.fyi ommunity-airdrop.top ystery-box.top cwszcg.com
        fonpromo.online""",
    # --- gambling (casinos, betting, lotteries, cloaked casino affiliate domains) ---
    "gambling": """bc.game bcgame.com bcgamevn1.com mycryptocasino.com coinlotto.xyz gohappyloop.com
        bcall-landingloop2.com play-leebet-4th.com alksportwin.com 968968.vip go021506.com go297532.com
        au-wave.xyz comboprime.site sitehoneymoney.com hhypec.com unlimc.net cbc-abs.org wolfauf.com
        mnr-blse21.com lexyway1.com gizboway62.com irisroute64.com fuguway610.com irwinway64.com
        jetway63.com freshway64.com martinway62.com izziway52.com legzoway61.com dripway61.com
        stardaway61.com roxway64.com solway65.com onegoway62.com flagmanway65.com volnaway611.com
        beef-route-three.com bitbetf.com""",
    # --- link shorteners and opaque redirectors (destination unknown, not resolved) ---
    "shortener": """bit.ly it.ly onelink.me app.link reurl.cc rebrand.ly tinyurl.com linktr.ee cutt.ly
        goo.gl short.gy shorturl.at share.google cgo.ac w-j.co nwsil.me apebond.click tyk.lol lkiu.cc
        activetrail.biz""",
    "redirector": """cas7.top cas6.top traf3.top rtp2.top pipe1.top nebula-thrust.com reamuteana.com
        mystic-route.com rainbow-highway.com gutreimice.com tareutaild.com lustrous-way.com
        stellar-vectorial.com enchanting-route.com nebula-vectorial.com nymph-pahd4.com""",
    # --- documents, forms, code, app stores, generic tools ---
    "tools": """google.com forms.gle notion.site docsend.com gitbook.io github.com zendesk.com apple.com
        translate.goog fast.com proxywing.com adspower.com nonsmm.com mm.do lever.co bot442.com""",
    # --- traditional finance (asset managers, ETFs) ---
    "tradfi": "blackrock.com fidelity.com grayscale.com ark-funds.com valkyrieinvest.com morganstanley.com",
    # --- everything else that is not news / politics ---
    "other": """donmai.us pixiv.net espn.com talksport.com skysports.com disneyplus.com kinocheck.com
        anarchiststickersarchive.org chatovi.online vibe7.cc mjnw.org mjnw.cc sos70.ru studio.com
        fa.net ee.com""",
}

CATEGORY: dict[str, str] = {d: cat for cat, ds in _C.items() for d in ds.split()}

# Crypto arm: default suspicion per category, then explicit exceptions.
SUSPICIOUS_DEFAULT = {
    "earn_scheme": "suspicious", "redirector": "suspicious", "gambling": "suspicious",
    "shortener": "unclear", "crypto_project": "unclear", "exchange": "legit",
    "trading_tool": "legit", "defi_wallet": "legit", "crypto_data": "legit",
    "crypto_quest": "legit", "tradfi": "legit", "tools": "legit",
}
SUSPICIOUS: dict[str, str] = {
    # lesser-known exchanges / tools: cannot be judged from the name
    **{d: "unclear" for d in """mgbx.com weed.com tovest.com mecp2p.com scandic.trade binibit.com
        otcdesks.cash usepaid.app junoswap.trade wanlend.finance xcp.fun""".split()},
    # crypto casinos with a public licence: gambling, not a scam by itself
    **{d: "unclear" for d in "bc.game bcgame.com mycryptocasino.com coinlotto.xyz polymarket.com".split()},
    # well-known projects
    **{d: "legit" for d in """chaingpt.org fetch.ai coti.io ankr.com ont.io stellar.org
        superintelligence.io zcashcommunity.com rollercoin.com getgrass.io coinbureau.com""".split()},
    # look-alike of a known project (Zcash) with its own explorer
    "zeczcash.com": "suspicious",
    # antidetect browser / SMM services, used for airdrop farming and fake engagement
    "adspower.com": "unclear", "nonsmm.com": "unclear", "mm.do": "unclear", "proxywing.com": "unclear",
    "bot442.com": "unclear",
}

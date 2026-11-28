import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import yfinance as yf

st.set_page_config(
    page_title="ICT Backtester | Szakdolgozat",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

if 'megnyitva' not in st.session_state:
    st.session_state['megnyitva'] = False

if not st.session_state['megnyitva']:
    st.markdown("<h1 style='text-align: center;'>🏛️ Algoritmikus Kereskedési és Backtesting Keretrendszer</h1>", unsafe_allow_html=True)
    st.markdown("<h3 style='text-align: center;'>👋 Üdvözöllek a Szimulációs Weboldalamon!</h3>", unsafe_allow_html=True)
    st.markdown("<h5 style='text-align: center; color: gray;'>Szakdolgozati demonstrációs szoftver | ICT koncepciók validálása</h5>", unsafe_allow_html=True)

    st.divider()
    st.markdown("""
    ### 📌 Miről szól ez a weboldal?
    Ez a felület egy **automatizált tőzsdei szimulátor**, amely azt hivatott bemutatni, hogyan teljesítene egy előre beprogramozott kereskedési stratégia a múltbeli és aktuális piaci adatokon. A rendszer a professzionális **ICT (Inner Circle Trader)** elméletekre épülő logikát alkalmazza, és teljesen automatikusan azonosítja a lehetséges vételi (Long) és eladási (Short) pontokat.

    A cél a laikusok számára is érthetővé tenni a **"backtesting" (visszatesztelés)** folyamatát: megmutatni, hogy egy szigorú matematikai és logikai szabályrendszer alapján működő algoritmus milyen hozamot és kockázatot produkált volna egy adott történelmi időszak alatt, emberi beavatkozás nélkül.
    """)
    st.info("""
    **🛠️ Útmutató a felülethez (Mi mit csinál?)**
    
    *   ⚙️ **Bal oldali sáv (Szimulációs Paraméterek):** Itt te magad szabhatod testre a szimulációt. Beállíthatod, hogy mekkora kezdőtőkével és mekkora pozíciómérettel induljon a teszt.
    *   📊 **Főoldali Teljesítmény mutatók:** Gyors és letisztult áttekintést ad az eredményekről (pl. elért nettó profit, nyerési arány, maximális tőkevisszaesés).
    *   📈 **Interaktív Árfolyam grafikon:** Vizuálisan követheted a piac mozgását. A zöld és piros nyilak jelölik a stratégia által generált konkrét belépési és kilépési pontokat.
    *   📋 **Kötésnapló és Visszaesés:** Részletes, táblázatos bizonyíték az összes végrehajtott tranzakcióról, beleszámítva a brókeri jutalékokat is, hogy a végeredmény minél valósághűbb legyen.
    """)
    st.markdown("<br>", unsafe_allow_html=True)
    st.error("""
    **🚨 JOGI ÉS KOCKÁZATI FIGYELMEZTETÉS**
    
    **A WEBOLDALON MEGJELENŐ ADATOK, ELEMZÉSEK ÉS EREDMÉNYEK KIZÁRÓLAG OKTATÁSI ÉS DEMONSTRÁCIÓS CÉLOKAT SZOLGÁLNAK, ÉS SEMMILYEN KÖRÜLMÉNYEK KÖZÖTT NEM MINŐSÜLNEK PÉNZÜGYI, BEFEKTETÉSI VAGY KERESKEDÉSI TANÁCSADÁSNAK!** 
    
    A MÚLTBELI TELJESÍTMÉNY NEM GARANCIA A JÖVŐBELI EREDMÉNYEKRE. A TŐZSDEI HATÁRIDŐS (FUTURES) KERESKEDÉS KIFEJEZETTEN KOCKÁZATOS, ÉS A BEFEKTETETT TŐKE TELJES ELVESZTÉSÉVEL IS JÁRHAT. MINDENKI KIZÁRÓLAG A SAJÁT FELELŐSSÉGÉRE, A SAJÁT TŐKÉJÉT KOCKÁZTATVA HOZ BEFEKTETÉSI DÖNTÉSEKET.
    """)
    st.markdown("<br>", unsafe_allow_html=True)

    o1, o2, o3 = st.columns([1, 2, 1])
    with o2:
        if st.button("Tudomásul vettem / Tovább a szimulációhoz", use_container_width=True, type="primary"):
            st.session_state['megnyitva'] = True
            st.rerun()
    st.stop()


class ICTStrategia:
    def __init__(self, adatok):
        self.adatok = adatok.copy()

    def jelzesek_generalasa(self):
        self.adatok['jelzes'] = 0
        vetel_feltetel = (
            ((self.adatok['ala_szuras'] == True) | (self.adatok['ala_szuras'].shift(1) == True))
            & (self.adatok['tores_fel'] == True)
            & (self.adatok['Close'] > self.adatok['vwap'])
        )
        eladas_feltetel = (
            ((self.adatok['fole_szuras'] == True) | (self.adatok['fole_szuras'].shift(1) == True))
            & (self.adatok['tores_le'] == True)
            & (self.adatok['Close'] < self.adatok['vwap'])
        )
        self.adatok.loc[vetel_feltetel, 'jelzes'] = 1
        self.adatok.loc[eladas_feltetel, 'jelzes'] = -1
        return self.adatok


class Portfolio:
    def __init__(self, adatok, kezdotoke, szorzo, jutalek):
        self.adatok = adatok.copy()
        self.kezdotoke = kezdotoke
        self.szorzo = szorzo
        self.jutalek = jutalek

    def szimulacio_futtatasa(self):
        self.adatok['pozicio'] = self.adatok['jelzes'].shift(1).fillna(0)
        self.adatok['ar_valtozas'] = self.adatok['Close'] - self.adatok['Close'].shift(1)
        self.adatok['eredmeny'] = self.adatok['pozicio'] * self.adatok['ar_valtozas'] * self.szorzo
        self.adatok['kotes_tortent'] = self.adatok['pozicio'].diff().abs() > 0
        self.adatok.loc[self.adatok['kotes_tortent'], 'eredmeny'] -= self.jutalek
        self.adatok['eredmeny'] = self.adatok['eredmeny'].fillna(0)
        self.adatok['egyenleg'] = self.kezdotoke + self.adatok['eredmeny'].cumsum()
        return self.adatok


@st.cache_data(show_spinner=False)
def adatok_betoltese(eszkoz):
    adat = yf.download(eszkoz, interval="1h", period="1y")
    if isinstance(adat.columns, pd.MultiIndex):
        adat.columns = adat.columns.droplevel(1)
    if adat.index.tz is not None:
        adat.index = adat.index.tz_localize(None)
    adat.dropna(inplace=True)

    adat['tipikus_ar'] = (adat['High'] + adat['Low'] + adat['Close']) / 3
    napi_csoportok = adat.groupby(adat.index.date)
    adat['napi_vol'] = napi_csoportok['Volume'].cumsum()
    adat['napi_vol_ar'] = (adat['tipikus_ar'] * adat['Volume']).groupby(adat.index.date).cumsum()
    adat['vwap'] = adat['napi_vol_ar'] / adat['napi_vol']

    azsiai_idoszak = adat.between_time('00:00', '08:00')
    napi_azsiai_max = azsiai_idoszak.groupby(azsiai_idoszak.index.date)['High'].max()
    napi_azsiai_min = azsiai_idoszak.groupby(azsiai_idoszak.index.date)['Low'].min()
    adat['azsiai_max'] = adat.index.date
    adat['azsiai_max'] = adat['azsiai_max'].map(napi_azsiai_max)
    adat['azsiai_min'] = adat.index.date
    adat['azsiai_min'] = adat['azsiai_min'].map(napi_azsiai_min)

    ablak = 5
    adat['lokalis_max'] = adat['High'].rolling(window=ablak).max().shift(1)
    adat['lokalis_min'] = adat['Low'].rolling(window=ablak).min().shift(1)
    adat['tores_fel'] = (adat['Close'] > adat['lokalis_max']) & (adat['Close'].shift(1) <= adat['lokalis_max'].shift(1))
    adat['tores_le'] = (adat['Close'] < adat['lokalis_min']) & (adat['Close'].shift(1) >= adat['lokalis_min'].shift(1))
    adat['ala_szuras'] = (adat['Low'] < adat['azsiai_min']) & (adat['Close'] > adat['azsiai_min']) & (adat['Open'] > adat['azsiai_min'])
    adat['fole_szuras'] = (adat['High'] > adat['azsiai_max']) & (adat['Close'] < adat['azsiai_max']) & (adat['Open'] < adat['azsiai_max'])
    return adat


cim_oszlop, szotar_oszlop = st.columns([5, 1])
with cim_oszlop:
    st.title("🏛️ Algoritmikus Kereskedési és Backtesting Keretrendszer")
    st.markdown("Szakdolgozati demonstrációs szoftver | **ICT (Inner Circle Trader) koncepciók validálása határidős piacokon**")

szotar_hely = szotar_oszlop.empty()
st.divider()

st.sidebar.header("⚙️ Szimulációs Paraméterek")
st.sidebar.text_input("Kereskedett Eszköz", value="Micro Nasdaq-100 (Tőzsdei Index)", disabled=True)
eszkoz = "MNQ=F"
kezdotoke = st.sidebar.number_input("Kezdőtőke (USD)", min_value=1000.0, value=10000.0, step=1000.0)
mennyiseg = st.sidebar.number_input("Kontraktus mennyiség (db)", min_value=1, value=10, step=1)
pontertek = st.sidebar.number_input("Pontérték (MNQ = 2 USD/pont)", value=2.0, disabled=True)

if st.sidebar.button("🚀 Szimuláció Futtatása", type="primary"):
    with st.spinner('Adatelemzés és stratégia validálása folyamatban...'):
        adatok = adatok_betoltese(eszkoz)
        strategia = ICTStrategia(adatok)
        jelzesek = strategia.jelzesek_generalasa()

        teljes_szorzo = mennyiseg * pontertek
        jutalek_oldalankent = mennyiseg * 0.75
        portfolio = Portfolio(
            jelzesek,
            kezdotoke=kezdotoke,
            szorzo=teljes_szorzo,
            jutalek=jutalek_oldalankent
        )
        eredmenyek = portfolio.szimulacio_futtatasa()

        eredmenyek['kotes_szam'] = eredmenyek['kotes_tortent'].cumsum()
        aktiv_kotesek = eredmenyek[eredmenyek['pozicio'] != 0]
        kotes_eredmenyek = aktiv_kotesek.groupby('kotes_szam')['eredmeny'].sum()
        osszes_kotes = len(kotes_eredmenyek)
        nyero_kotesek = (kotes_eredmenyek > 0).sum()
        nyeresi_arany = (nyero_kotesek / osszes_kotes * 100) if osszes_kotes > 0 else 0

        vegso_egyenleg = eredmenyek['egyenleg'].iloc[-1]
        netto_profit = vegso_egyenleg - kezdotoke
        hozam = (netto_profit / kezdotoke) * 100

        with szotar_hely:
            with st.popover("📖 Fogalomtár"):
                st.markdown("""
                ### 📈 Tőzsdei és Backtesting Alapfogalmak
                * **Backtesting (Visszatesztelés):** Egy kereskedési stratégia múltbeli piaci adatokon történő tesztelése, hogy lássuk, hogyan teljesített volna élesben.
                * **Commission (Jutalék):** A brókercég által a tranzakciókért felszámolt díj. A szimuláció ezt is beleszámolhatja a valósághű eredményekért.
                * **Drawdown (Visszaesés):** A tőke maximális százalékos csökkenése egy adott időszak alatt, a legmagasabb elért ponttól számítva. A stratégia kockázatosságát mutatja.
                * **Equity (Egyenleg):** A kereskedési számla aktuális, valós idejű egyenlege.
                * **Long (Vétel):** Pozíció nyitása az árfolyam emelkedésére számítva. Profitot akkor termel, ha az ár felfelé mozog.
                * **Pip / Pont:** A minimális ármozgás mértékegysége a tőzsdén.
                * **Profit Factor (Profit Tényező):** A bruttó nyereség és a bruttó veszteség aránya. Ha 1 felett van, a stratégia nyereséges.
                * **Sharpe-ráta:** A befektetés kockázattal korrigált hozamát méri. Minél magasabb, annál jobb (az 1 feletti érték már jónak számít).
                * **Short (Eladás):** Pozíció nyitása az árfolyam csökkenésére számítva (shortolás). Profitot akkor termel, ha az árfolyam esik.
                * **Slippage (Csúszás):** A különbség a várt ár és a tényleges végrehajtási ár között, ami a piac gyors mozgása miatt alakulhat ki.
                * **Stop Loss (SL - Veszteségvágó):** Egy előre beállított árszint, ahol a rendszer automatikusan lezárja a pozíciót, hogy megakadályozza a további veszteségeket.
                * **Take Profit (TP - Célár):** Egy előre beállított árszint, ahol a rendszer automatikusan lezárja a pozíciót, realizálva az elért nyereséget.
                * **Ticker (pl. MNQ=F):** A tőzsdei termék egyedi azonosító kódja. Az MNQ=F a Micro E-mini Nasdaq-100 indexet jelöli a határidős piacon.
                * **Win Rate (Nyerési arány):** A nyereséggel zárult tranzakciók aránya az összes tranzakcióhoz képest.
                
                ---
                
                ### 🏛️ ICT / SMC (Intézményi) Fogalmak
                * **BOS (Break of Structure):** Piaci struktúratörés. A trend folytatódását jelzi egy korábbi csúcs vagy mélypont áttörésével.
                * **BSL / SSL (Buy / Sell Side Liquidity):** Vételi és eladási likviditás. Olyan árszintek (korábbi csúcsok és mélypontok), ahol sok lakossági megbízás (Stop Loss) halmozódik fel.
                * **CHoCH (Change of Character):** Karakterváltás. Az első komolyabb jele annak, hogy a jelenlegi trend megfordulhat.
                * **Displacement (Elmozdulás):** Erőteljes, nagy gyertyákkal történő ármozgás, amely gyakran intézményi beavatkozásra utal, és FVG-ket hagy maga után.
                * **FVG (Fair Value Gap - Méltányos érték rés):** Jelentős, hirtelen árfolyam-elmozdulás után keletkező űr a grafikonon, amelyet a piac a későbbiekben gyakran hajlamos "betölteni".
                * **ICT / SMC (Inner Circle Trader / Smart Money Concepts):** Intézményi kereskedési módszertanok, amelyek a nagy szereplők ("okos pénz") feltételezett piaci mozgásait próbálják lekövetni.
                * **Killzone:** Konkrét időszakok a nap folyamán (pl. London vagy New York nyitás), amikor a legnagyobb a piaci volumen és a legkiszámíthatóbbak az intézményi mozgások.
                * **OB (Order Block - Megbízási blokk):** Egy olyan zóna (gyertya), ahol a nagy intézményi szereplők korábban jelentős mennyiségű pozíciót építettek ki.
                * **OTE (Optimal Trade Entry):** Optimális belépési pont. A Fibonacci szintek alapján (általában 62% és 79% között) meghatározott ideális zóna a pozíciónyitásra.
                """)

        eddigi_csucs = eredmenyek['egyenleg'].cummax()
        visszaeses = (eredmenyek['egyenleg'] - eddigi_csucs) / eddigi_csucs
        max_visszaeses = visszaeses.min() * 100

        napi_egyenleg = eredmenyek['egyenleg'].resample('D').last().dropna()
        napi_hozam = napi_egyenleg.pct_change().dropna()
        sharpe_rata = (napi_hozam.mean() / napi_hozam.std()) * np.sqrt(252) if len(napi_hozam) > 1 else 0

        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Záró Egyenleg", f"${vegso_egyenleg:,.2f}", f"{hozam:.2f}% Hozam")
        m2.metric("Nettó Profit", f"${netto_profit:,.2f}")
        m3.metric("Nyerési Arány (Win Rate)", f"{nyeresi_arany:.2f}%")
        m4.metric("Max Drawdown", f"{max_visszaeses:.2f}%")
        m5.metric("Sharpe-ráta", f"{sharpe_rata:.2f}")
        st.divider()

        ful1, ful2, ful3, ful4, ful5 = st.tabs([
            "📊 Grafikonok és Árfolyam",
            "📉 Visszaesés (Drawdown)",
            "📋 Kötésnapló",
            "📖 Módszertan",
            "🔴 Élő Piaci Szignál"
        ])

        with ful1:
            st.subheader("Interaktív Árfolyam grafikon")
            abra = go.Figure()
            abra.add_trace(go.Candlestick(
                x=eredmenyek.index,
                open=eredmenyek['Open'],
                high=eredmenyek['High'],
                low=eredmenyek['Low'],
                close=eredmenyek['Close'],
                name='Árfolyam',
                increasing_line_color='#089981',
                decreasing_line_color='#f23645'
            ))

            veteli_jelek = eredmenyek[eredmenyek['jelzes'] == 1]
            abra.add_trace(go.Scatter(
                x=veteli_jelek.index, y=veteli_jelek['Low'] - 20,
                mode='markers', marker=dict(symbol='triangle-up', color='lightgreen', size=12, line=dict(color='black', width=1)),
                name='Vétel (Long)'
            ))

            eladasi_jelek = eredmenyek[eredmenyek['jelzes'] == -1]
            abra.add_trace(go.Scatter(
                x=eladasi_jelek.index, y=eladasi_jelek['High'] + 20,
                mode='markers', marker=dict(symbol='triangle-down', color='red', size=12, line=dict(color='black', width=1)),
                name='Eladás (Short)'
            ))

            abra.update_layout(
                height=700,
                xaxis_rangeslider_visible=False,
                margin=dict(l=10, r=10, t=40, b=10),
                yaxis=dict(
                    tickformat=".0f",
                    side="right",
                    title="Árfolyam"
                ),
                xaxis=dict(
                    type="date",
                    rangebreaks=[dict(bounds=["sat", "mon"])]
                ),
                annotations=[
                    dict(
                        x=0.01, y=0.98,
                        xref="paper", yref="paper",
                        text="<span style='font-size:14px; color:#d1d4dc;'>Micro E-mini Nasdaq-100 (MNQ) · 1h · CME</span>",
                        showarrow=False,
                        xanchor="left", yanchor="top",
                        bgcolor="rgba(19, 23, 34, 0.8)",
                        bordercolor="rgba(41, 98, 255, 0.7)",
                        borderwidth=1,
                        borderpad=6
                    )
                ]
            )
            st.plotly_chart(abra, use_container_width=True)

        with ful2:
            st.subheader("Tőkevisszaesés (Underwater Curve)")
            visszaeses_abra = go.Figure()
            visszaeses_abra.add_trace(go.Scatter(
                x=visszaeses.index,
                y=visszaeses * 100,
                mode='lines',
                fill='tozeroy',
                line=dict(color='red'),
                name='Visszaesés %'
            ))
            visszaeses_abra.update_layout(height=400, template="plotly_dark", yaxis_title="Visszaesés (%)")
            st.plotly_chart(visszaeses_abra, use_container_width=True)

        with ful3:
            st.subheader("Végrehajtott Tranzakciók (Kereskedési Napló)")
            kotesek = []
            belepesi_ido = None
            belepesi_ar = 0.0
            pozicio_irany = 0
            vegrehajtott = eredmenyek[eredmenyek['kotes_tortent'] == True]

            for ido, sor in vegrehajtott.iterrows():
                akt_poz = sor['pozicio']
                if pozicio_irany != 0 and akt_poz != pozicio_irany:
                    kilepesi_ar = sor['Open']
                    kotes_eredmeny = (kilepesi_ar - belepesi_ar) * pozicio_irany * teljes_szorzo - (2 * jutalek_oldalankent)
                    kotesek.append({
                        'Instrument': eszkoz.split('=')[0],
                        'Open time': belepesi_ido.strftime('%Y-%m-%d %H:%M'),
                        'Close time': ido.strftime('%Y-%m-%d %H:%M'),
                        'Side': 'Long' if pozicio_irany == 1 else 'Short',
                        'Quantity': int(mennyiseg),
                        'Entry Price': belepesi_ar,
                        'Exit Price': kilepesi_ar,
                        'Net P&L': kotes_eredmeny
                    })
                    pozicio_irany = 0
                if pozicio_irany == 0 and akt_poz != 0:
                    pozicio_irany = akt_poz
                    belepesi_ido = ido
                    belepesi_ar = sor['Open']

            kotes_tabla = pd.DataFrame(kotesek)
            if not kotes_tabla.empty:
                st.write(f"**Összes lezárt kötés:** {len(kotes_tabla)} db")

                def szinezes(ertek):
                    if isinstance(ertek, (int, float)):
                        return 'color: #00fa9a;' if ertek > 0 else ('color: #ff4b4b;' if ertek < 0 else '')
                    if ertek == 'Long':
                        return 'color: #00fa9a;'
                    if ertek == 'Short':
                        return 'color: #ff4b4b;'
                    return ''

                formazott = kotes_tabla.style.format({
                    'Entry Price': '${:.2f}',
                    'Exit Price': '${:.2f}',
                    'Net P&L': '${:.2f}'
                }).map(szinezes, subset=['Net P&L', 'Side'])
                st.dataframe(formazott, use_container_width=True, hide_index=True)
            else:
                st.info("Nincs megjeleníthető lezárt tranzakció.")

        with ful4:
            st.subheader("Az alkalmazott ICT / SMC Stratégia Logikája és Architektúrája")
            st.markdown("""
            Ez a szimulációs keretrendszer az **Inner Circle Trader (ICT)** és a **Smart Money Concepts (SMC)** 
            árképzési modelljeinek algoritmikus leképezésén alapul. A stratégia célja, hogy a kiskereskedelmi (retail) 
            piaci szereplők likviditásának begyűjtését követően, az intézményi tőke (Smart Money) mozgásával egy irányban vegyen fel pozíciókat.
            """)
            st.divider()
            st.markdown("### 🔍 A Belépési Szignál Felépítése (Lépésről Lépésre)")
            st.markdown("Az algoritmus egy szigorú, 3 lépcsős feltételrendszert vizsgál. Az alábbiakban egy **Long (Vételi)** pozíció kialakulását szemléltetjük.")

            st.code(r"""
      [3] CHoCH (Market Structure Shift)
             /|        
            / |       /  <-- [4] ENTRY (Belépés a VWAP felett)
           /  |      / 
    ------/---|-VWAP/----------- (Intézményi Átlagár)
         /    |    /   
    \   /     |   /
     \ /      |  /
    --x-------|--x-------------- SSL (Sell-Side Liquidity / Ázsiai mélypont)
      |        \ /
      |         | <-- [2] Hamis kitörés, Stop-Lossok kiütése
     [1]       Sweep (Likviditás begyűjtés)
            """, language="text")

            k1, k2, k3 = st.columns(3)
            with k1:
                st.error("""
                **1. Liquidity Sweep (Vadászat)**  
                **Célpont:** Ázsiai mélypont (SSL).  
                **Logika:** A piac szándékosan bezuhan a korábbi támasz alá. Itt aktiválódnak a kiskereskedők eladási (Sell Stop) megbízásai. 
                A Smart Money ezt a hirtelen jövő eladói likviditást használja fel arra, hogy hatalmas mennyiségű vételi pozíciót építsen ki anélkül, hogy az árat túl korán felvinné.
                """)
            with k2:
                st.warning("""
                **2. CHoCH / BOS (Struktúra Törés)**  
                **Célpont:** Korábbi lokális csúcs.  
                **Logika:** A puszta leszúrás nem elég. Várjuk a "Displacement"-et (erőteljes elmozdulást). 
                Ha az árfolyam a leszúrás után agresszívan megfordul, és egy korábbi ellenállás (5-ös ablakú csúcs) felett zár, 
                az megerősíti, hogy az intézmények átvették az irányítást (Change of Character).
                """)
            with k3:
                st.success("""
                **3. VWAP Szűrő (Belépés)**  
                **Célpont:** Intézményi átlagár.  
                **Logika:** A pozíció felvételének utolsó feltétele. Long jelzés esetén az árfolyamnak a 
                napi Volumen-súlyozott Átlagár (VWAP) felett kell elhelyezkednie. Ez az indikátor a volumen alapján 
                mutatja a valós piaci egyensúlyt; a felette lévő árfolyam erős bika trendet igazol.
                """)
            st.divider()
            st.markdown("### 🔄 Piaci Irányok Logikája")
            oszlop_vetel, oszlop_eladas = st.columns(2)
            with oszlop_vetel:
                st.success("**VÉTEL (LONG) SZABÁLYOK:**\n1. Árfolyam az Ázsiai mélypont alá szúr (Sweep)\n2. Gyertya a korábbi lokális csúcs felett zár (CHoCH)\n3. Árfolyam > VWAP (Trend megerősítése)")
            with oszlop_eladas:
                st.error("**ELADÁS (SHORT) SZABÁLYOK:**\n1. Árfolyam az Ázsiai csúcs fölé szúr (Sweep)\n2. Gyertya a korábbi lokális mélypont alatt zár (CHoCH)\n3. Árfolyam < VWAP (Trend megerősítése)")
            st.divider()
            with st.expander("🧮 Matematikai háttér: A VWAP (Volume Weighted Average Price) számítása"):
                st.markdown("Az algoritmus napi szinten újrainduló (Anchored) VWAP-ot használ, az alábbi képlet alapján:")
                st.latex(r"""VWAP = \frac{\sum_{i=1}^{n} (P_i \times V_i)}{\sum_{i=1}^{n} V_i}""")
                st.markdown("""
                * **$P_i$**: A *Típusos Ár* (Typical Price): $(High + Low + Close) / 3$
                * **$V_i$**: A kereskedett volumen (Volume).
                * **$n$**: A napi kereskedési ciklus kezdete óta eltelt periódusok száma.
                """)

        with ful5:
            st.subheader("🔴 Valós Idejű Piaci Figyelő")
            st.markdown("Az algoritmus a legutolsó letöltött gyertya alapján elemzi a jelenlegi piaci állapotot.")
            utolso_gyertya = eredmenyek.iloc[-1]
            ny_ido = eredmenyek.index[-1].tz_localize('America/New_York')
            hu_ido = ny_ido.tz_convert('Europe/Budapest')
            utolso_ido = hu_ido.strftime("%Y-%m-%d %H:%M")
            st.write(f"**Utolsó frissítés (gyertya zárása):** {utolso_ido}")

            u1, u2, u3 = st.columns(3)
            u1.metric("Aktuális Árfolyam (Close)", f"{utolso_gyertya['Close']:.2f}")
            u2.metric("Napi VWAP", f"{utolso_gyertya['vwap']:.2f}")
            u3.metric("Ázsiai Minimum (Low)", f"{utolso_gyertya['azsiai_min']:.2f}")

            @st.dialog("🔔 Figyelem: Új Piaci Szignál!")
            def felugro_ablak(jel, ar):
                if jel == 1:
                    st.success(f"**VÉTEL (Long)** szignál a piacon!\n\nZáróár: {ar:.2f} USD")
                elif jel == -1:
                    st.error(f"**ELADÁS (Short)** szignál a piacon!\n\nZáróár: {ar:.2f} USD")
                st.info("A folytatáshoz zárd be az ablakot a jobb felső X-szel.")

            utolso_jelzes = utolso_gyertya['jelzes']
            if 'ablak_megjelent' not in st.session_state:
                st.session_state.ablak_megjelent = False

            st.markdown("### 🔔 Aktuális Szignál Állapot")
            if utolso_jelzes == 1:
                st.success(f"Élő szignál: **VÉTEL (Long)** a legutolsó záróáron: {utolso_gyertya['Close']:.2f}")
                if not st.session_state.ablak_megjelent:
                    felugro_ablak(1, utolso_gyertya['Close'])
                    st.session_state.ablak_megjelent = True
            elif utolso_jelzes == -1:
                st.error(f"Élő szignál: **ELADÁS (Short)** a legutolsó záróáron: {utolso_gyertya['Close']:.2f}")
                if not st.session_state.ablak_megjelent:
                    felugro_ablak(-1, utolso_gyertya['Close'])
                    st.session_state.ablak_megjelent = True
            else:
                st.info("Jelenleg nincs aktív vételi vagy eladási szignál a piacon.")
                st.session_state.ablak_megjelent = False
            st.divider()

        if st.button("🔄 Szimuláció frissítése", use_container_width=True):
            st.cache_data.clear()
            st.rerun()
else:
    st.info("👈 Kérlek, indítsd el a szimulációt az oldalsávon található gombbal!")
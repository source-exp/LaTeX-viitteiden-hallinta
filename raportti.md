# Projektin kulkuraportti

**Osallistujat:** Andres Aarnela, Aatto Airaksinen, Oiva Rania ja Tiina Valtias

Tässä raportissa kerrataan projektin neljä sprinttiä retrospektiivimuistiinpanojen ja projektin GitHub-työhistorian pohjalta. Sprintistä 4 ei ole erillisiä retrospektiivimuistiinpanoja, joten viimeisen sprintin havainnot perustuvat toteutettuihin tehtäviin ja ryhmältä saatuihin täydennyksiin.

## Sprintti 1: 10.–18.11.2026

Projektin alussa rakennettiin Flask-sovelluksen perusta. Työhön kuuluivat kirjojen lisääminen, näyttäminen ja poistaminen, tietojen tallennus sekä ensimmäiset validoinnit. Samalla otettiin käyttöön Robot Framework -testejä ja sovelluksen CI- ja OKD-julkaisuun liittyviä käytäntöjä. Teknisesti alkuvaiheessa piti saada sovelluksen käynnistys, testaus ja julkaisu toimimaan yhtenä kokonaisuutena. GitHub Actionsin ja sovelluksen portin yhtenäistäminen sekä julkaistavan GHCR-kuvan nimen korjaaminen näkyvät myös tehdyissä muutoksissa.

Ryhmän retrospektiivissä projektin alun vahvuuksiksi kirjattiin hyvä viestintä, oma-aloitteisuus, työn sujuminen ja työnjaon onnistuminen. Parannettavaa löydettiin esityksiin valmistautumisesta ja ajoissa paikalle tulemisesta. Sovimme, että toinen ryhmäläinen katselmoi jokaisen pull requestin ja että jokainen PR muodostaisi mahdollisimman itsenäisesti testattavan kokonaisuuden. Katselmointikäytäntö toteutui. PR:n itsenäisyys toteutui vain osittain, koska esimerkiksi Flaskin reitti ja käyttöliittymä jaettiin joskus erillisiksi tehtäviksi työn rajaamiseksi.

Myös käynnistysvaiheen ohjeistus tuntui ryhmän mielestä tarpeettoman raskaalta: laaja dokumentaatio ja epäselvät, monimutkaiset aloitusvaiheet veivät aikaa ja tekivät ensimmäisestä sprintistä tarpeettoman monimutkaisen. Jatkossa aloitusohjeet kannattaa pitää lyhyinä, selkeinä ja käytännön tekemiseen suoraan johtavina.

## Sprintti 2: 18.–25.11.2026

Toisessa sprintissä sovellukseen lisättiin muun muassa lähteiden hakua ja muokkaamista, tukea useammille viitetyypeille sekä BibTeX-tiedoston muodostamista. Työ laajeni yksittäisestä kirja-aineistosta erilaisten lähteiden käsittelyyn, mikä edellytti muutoksia tietokantaan, Flask-reitteihin, näkymiin ja testeihin.

Kun haku laajeni eri viitetyyppeihin, selaintestien odotuksia piti myös korjata vastaamaan uutta toimintaa. Edellisen sprintin parannukset näkyivät aikatauluissa: ryhmä kiinnitti niihin enemmän huomiota, ja aiemmin esiin nousseet yhteistyön vahvuudet jatkuivat. Seuraavaksi päätimme priorisoida tehtävät toteutusjärjestyksessä, tarkistaa ohjelman kokonaisuutena ennen katselmointia ja katsoa PR:iä useammin, etteivät ne jäisi odottamaan. Priorisointi parani, mutta kattava tarkistus jäi edelleen kehityskohteeksi. PR:ien käsittely nopeutui osittain. Sprintin kokemuksena korostui, että yksittäinen toteutustehtävä ei aina näytä kaikkia siihen liittyviä käyttäjän toimintoja; hyväksymiskriteerit ja testit pitää käydä läpi ennen kuin työ merkitään valmiiksi.

## Sprintti 3: 25.11.–2.12.2026

Kolmannessa sprintissä kehitettiin muun muassa lajittelua ja suodattamista, tägien lisäämistä ja käyttöä haussa sekä yksittäisen viitteen BibTeX-vientiä. Lisäksi testejä ja kattavuusraportointia laajennettiin. Toimintojen lisääntyessä niiden yhteensopivuuden tarkistaminen muuttui tärkeämmäksi: retrospektiivissä nostettiin esiin, että puutteellisesti huomioidut ominaisuudet olivat aiheuttaneet bugeja.

Ryhmän seuraavat kehityskohteet olivat ominaisuuksien toteuttaminen loogisina kokonaisuuksina, työn tasaisempi jakaminen ja toiston välttäminen koodia kirjoitettaessa. Nämä havainnot liittyivät sekä suunnitteluun että tekniseen toteutukseen. Ennen koodaamista olisi pitänyt sopia tarkemmin, mitä käyttäjäpolkua muutos koskee ja miten se testataan. Näin erilliset osat eivät jäisi toimimaan vain omissa testeissään, ja samaa logiikkaa ei tarvitsisi toteuttaa moneen kertaan.

## Sprintti 4: 2.–8.12.2026

Viimeisessä sprintissä lisättiin esimerkiksi DOI- ja ISBN-tunnisteiden tietohaku, viitteiden sivutus, tageihin liittyvää hakua sekä käyttöliittymän ja saavutettavuuden tarkistuksia. Testejä päivitettiin samalla vastaamaan sovittuja ominaisuuksia. Työn aikana huomattiin sivutukseen liittyvä ero: näkymä näytti viisi viitettä, vaikka tavoitteena oli kymmenen. Myös tagien haku käytiin läpi ja toteutettiin. Yhdellä ryhmän jäsenellä Playwright ei toiminut vanhalla käyttöjärjestelmällä, mikä vaikeutti selaintestien käyttöä. Tästä opittiin erottamaan testausympäristön rajoite varsinaisesta sovellusvirheestä.

Sprintistä ei ole erillisiä retrospektiivimuistiinpanoja eikä ryhmällä ollut muita yhteisiä havaintoja kirjattavana. Siksi raportin Sprint 4 -arvio rajautuu edellä mainittuihin teknisiin havaintoihin eikä esitä niitä kattavana kuvauksena kaikkien kokemuksista.

## Mitä opimme ja mitä tekisimme seuraavalla kerralla

Ryhmätyö, ohjelmointi ja sen ennakkoon suunnittelu, mitä tehdään, olivat asioita, joita halusimme oppia. Projektissa harjoittelimme niitä yhteisen sovelluksen parissa sekä tehtävien jakamista, Git-haaroja ja pull request -katselmointia, automaattista testausta, CI:tä ja sovelluksen julkaisemista. Projektin aikana kävi selväksi, että kun kokonaisuus, hyväksymiskriteerit ja testit sovitaan ennen toteutusta, kehitystyö etenee johdonmukaisemmin.

Seuraavalla kerralla aloittaisimme lyhyellä ja toimivaksi testatulla käyttöönottopolulla. Jakaisimme ominaisuudet mahdollisuuksien mukaan käyttäjän kannalta kokonaisiksi, testattaviksi PR:iksi ja sopisimme riippuvuudet näkyvästi. Työn edistymistä ja PR:iä seurattaisiin säännöllisesti, ja testit ajettaisiin sekä hyväksymiskriteerit tarkistettaisiin ennen katselmointipyyntöä. Lisäksi varaisimme aikaa sen varmistamiseen, että kehittäjien testausympäristöt tukevat projektissa käytettyjä työkaluja.

Emme kokeneet hyödylliseksi liian suurta alkuvaiheen dokumentaatiota tai epäselviä ja monimutkaisia aloitustoimia. Esimerkiksi [boilerplate-ohjeiden](https://github.com/ohjelmistotuotanto-hy/miniprojekti-boilerplate/blob/main/misc/ohjeita.md) kaltaiset aineistot kannattaa rajata projektin kannalta olennaiseen ja täydentää täsmällisillä, helposti seurattavilla käynnistysohjeilla. Ensimmäisen sprintin aloitus olisi ollut selkeämpi, jos toteutuksen vaiheet ja tavoitteet olisi sovittu tiiviisti etukäteen.

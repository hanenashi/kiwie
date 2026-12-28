# KIWIE

**Kiwi je mrtvý, ať žije KIWIE!**

Experimentální prohlížeč pro Android postavený na vlastním sestavení Chromia, zaměřený na nový Okoun, klasický Okoun a OPU.

Při práci se selektory začněte v [Okoun Gateway](https://github.com/hanenashi/okoun-gateway), v souboru `docs/okounguts.md`. Gateway spravuje slovníky `OkoungutsNew` a `OkoungutsClassic`. Integrace Kiwounu používá klasický Okoun na `prastary.okoun.cz`.

## Co už funguje

- Vlastní sestavení Chromia 159 pro ARM64, ověřené na telefonu Pixel.
- Vestavěný prohlížeč obrázků OPULE, bez nutnosti instalovat rozšíření.
- Vlastní název a zombifikovaná ikona.
- Vzdálené ladění přes ADB a Chrome DevTools.

## Co chystáme

- Integraci KIWOUNu, BOKOUNu a dalších funkcí OPULE.
- Rozhraní a ovládání přizpůsobené Okounu.
- Samostatné aktualizace modulů z GitHubu bez nutnosti překompilovat celý prohlížeč.
- Lepší zachování relace a stavu stránky při uspání telefonu.
- Zeštíhlení Chromia a odstranění nepotřebných funkcí při zachování bezpečnosti.

První sestavení vzniklo na deset let starém i7-6700K s 16 GB RAM, řízeném na dálku z mobilu.

**Stav (14. 12. 2026):** raný funkční prototyp, zatím bez veřejné verze k instalaci. Nejde o oficiální pokračování Kiwi Browseru.

Více: [plán vývoje](roadmap.md) · [technické poznámky](archaeology.md) · [deník sestavení](buildlog.md).

"""Build references.bib: journal articles from Crossref metadata (DOIs verified), the rest by hand.

Usage: python scripts/make_bib.py [--search]

For every DOI the script downloads the Crossref record, checks that the first
author's surname appears in the citation key and that the year matches, and
writes a BibTeX entry from the record. Mismatches are reported and the entry
is not written. --search queries Crossref for the entries listed in SEARCH and
prints the best candidates, to help find DOIs for older articles.
"""

import html
import json
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
UA = {"User-Agent": "crisislab-course/1.0 (mailto:course@example.org)"}

DOIS = {
    "AbreuBrunnermeier2003": "10.1111/1468-0262.00393",
    "AcemogluOzdaglarTahbazSalehi2015": "10.1257/aer.20130456",
    "AcharyaDrechslerSchnabl2014": "10.1111/jofi.12206",
    "AcharyaEisertEufingerHirsch2018": "10.1093/rfs/hhy045",
    "AcharyaPedersenPhilipponRichardson2017": "10.1093/rfs/hhw088",
    "AcharyaSchnablSuarez2013": "10.1016/j.jfineco.2012.09.004",
    "AdelinoSchoarSeverino2016": "10.1093/rfs/hhw018",
    "AdrianBrunnermeier2016": "10.1257/aer.20120555",
    "AdrianCovitzLiang2015": "10.1146/annurev-financial-111914-042008",
    "AdrianShin2010": "10.1016/j.jfi.2008.12.002",
    "Akerlof1970": "10.2307/1879431",
    "AlessiDetken2011": "10.1016/j.ejpoleco.2011.01.003",
    "AllenGale2000": "10.1086/262109",
    "AuerbachGorodnichenko2012": "10.1257/pol.4.2.1",
    "Ball2014": "10.4337/ejeep.2014.02.02",
    "BaronVernerXiong2021": "10.1093/qje/qjaa034",
    "BattistonEtAl2017": "10.1038/nclimate3255",
    "BenmelechDlugosz2009": "10.1016/j.jmoneco.2009.04.007",
    "Bignon2012": "10.1111/j.1468-0289.2011.00606.x",
    "Ball2018": "10.1017/9781108355742",
    "Bernanke1995": "10.2307/2077848",
    "Wicker1996": "10.1017/CBO9780511571985",
    "Blanchard2019": "10.1257/aer.109.4.1197",
    "BlanchardLeigh2013": "10.1257/aer.103.3.117",
    "BlanchardWatson1982": "10.3386/w0945",
    "BluwsteinEtAl2023": "10.1016/j.jinteco.2023.103773",
    "BordaloGennaioliShleifer2018": "10.1111/jofi.12586",
    "BordoKydland1995": "10.1006/exeh.1995.1019",
    "BordoRockoff1996": "10.1017/S0022050700016491",
    "BrownleesEngle2017": "10.1093/rfs/hhw060",
    "Brunnermeier2009": "10.1257/jep.23.1.77",
    "BrunnermeierNagel2004": "10.1111/j.1540-6261.2004.00690.x",
    "BrunnermeierOehmke2013": "10.1016/B978-0-44-459406-8.00018-4",
    "BrunnermeierPedersen2009": "10.1093/rfs/hhn098",
    "BrunnermeierSannikov2014": "10.1257/aer.104.2.379",
    "BussiereFratzscher2006": "10.1016/j.jimonfin.2006.07.007",
    "CaballeroFarhiGourinchas2008": "10.1257/aer.98.1.358",
    "CaldaraIacoviello2022": "10.1257/aer.20191823",
    "CalomirisMason2003": "10.1257/000282803322157188",
    "Calvo1998": "10.1080/15140326.1998.12040516",
    "CampbellShiller1988": "10.1093/rfs/1.3.195",
    "CarlssonVanDamme1993": "10.2307/2951491",
    "CerraSaxena2008": "10.1257/aer.98.1.439",
    "CeruttiClaessensLaeven2017": "10.1016/j.jfs.2015.10.004",
    "ChangVelasco2001": "10.1162/00335530151144087",
    "ChengRainaXiong2014": "10.1257/aer.104.9.2797",
    "ChodorowReich2019": "10.1257/pol.20160465",
    "ColeKehoe2000": "10.1111/1467-937X.00123",
    "CorsettiPesentiRoubini1999": "10.1016/S0922-1425(99)00019-5",
    "CovalJurekStafford2009": "10.1257/jep.23.1.3",
    "CovitzLiangSuarez2013": "10.1111/jofi.12023",
    "DeGrauwe2012": "10.1111/j.1467-8462.2012.00691.x",
    "DeLongDeLongClarkePearson1988": "10.2307/2531595",
    "DeLongShleiferSummersWaldmann1990": "10.1086/261703",
    "DemirgucKuntDetragiache2002": "10.1016/S0304-3932(02)00171-X",
    "DiamondDybvig1983": "10.1086/261155",
    "DrehmannJuselius2014": "10.1016/j.ijforecast.2013.10.002",
    "Eggertsson2008": "10.1257/aer.98.4.1476",
    "EggertssonKrugman2012": "10.1093/qje/qjs023",
    "EggertssonWoodford2003": "10.1353/eca.2003.0010",
    "EichengreenHausmann1999": "10.3386/w7418",
    "EichengreenRoseWyplosz1995": "10.2307/1344591",
    "EichengreenSachs1985": "10.1017/S0022050700035178",
    "EisenbergNoe2001": "10.1287/mnsc.47.2.236.9835",
    "FalatoGoldsteinHortacsu2021": "10.1016/j.jmoneco.2021.07.001",
    "FarhiTirole2018": "10.1093/restud/rdx059",
    "FernaldHallStockWatson2017": "10.1353/eca.2017.0000",
    "Fisher1933": "10.2307/1907327",
    "FloodGarber1984": "10.1016/0022-1996(84)90002-3",
    "FooteGerardiWillen2012": "10.3386/w18082",
    "ForbesRigobon2002": "10.1111/0022-1082.00494",
    "FrankelRose1996": "10.1016/S0022-1996(96)01441-9",
    "FrehenGoetzmannRouwenhorst2013": "10.1016/j.jfineco.2012.12.008",
    "FunkeSchularickTrebesch2016": "10.1016/j.euroecorev.2016.03.006",
    "Garber1989": "10.1086/261615",
    "Geanakoplos2010": "10.1086/648285",
    "GiglioKellyStroebel2021": "10.1146/annurev-financial-102620-103311",
    "GoldsteinPauzner2005": "10.1111/j.1540-6261.2005.00762.x",
    "Gorton1985": "10.1017/S0022050700033957",
    "Gorton1988": "10.1093/oxfordjournals.oep.a041885",
    "GortonMetrick2012": "10.1016/j.jfineco.2011.03.016",
    "GreenwoodShleiferYou2019": "10.1016/j.jfineco.2018.09.002",
    "HaddadMoreiraMuir2021": "10.1093/rfs/hhaa145",
    "Hamilton1987": "10.1016/0304-3932(87)90045-6",
    "IvashinaScharfstein2010": "10.1016/j.jfineco.2009.12.001",
    "JiangMatvosPiskorskiSeru2024": "10.1016/j.jfineco.2024.103899",
    "JordaSchularickTaylor2013": "10.1111/jmcb.12069",
    "JordaSchularickTaylor2015": "10.1016/j.jmoneco.2015.08.005",
    "JordaSchularickTaylor2017": "10.1086/690241",
    "JordaTaylor2016": "10.1111/ecoj.12332",
    "KacperczykSchnabl2010": "10.1257/jep.24.1.29",
    "KaminskyReinhart1999": "10.1257/aer.89.3.473",
    "KaminskyReinhart2000": "10.1016/S0022-1996(99)00040-9",
    "KeysMukherjeeSeruVig2010": "10.1162/qjec.2010.125.1.307",
    "KirilenkoKyleSamadiTuzun2017": "10.1111/jofi.12498",
    "KiyotakiMoore1997": "10.1086/262072",
    "KrishnamurthyNagelOrlov2014": "10.1111/jofi.12168",
    "KrishnamurthyNagelVissingJorgensen2018": "10.1093/rof/rfx053",
    "KrishnamurthyVissingJorgensen2011": "10.1353/eca.2011.0019",
    "Krugman1979": "10.2307/1991793",
    "Krugman1998": "10.2307/2534694",
    "KrugmanCurrency1999": "10.1023/A:1008741113074",
    "LaevenValencia2013": "10.1057/imfer.2013.12",
    "LaevenValencia2020": "10.1057/s41308-020-00107-3",
    "LamontThaler2003": "10.1086/367683",
    "Lane2012": "10.1257/jep.26.3.49",
    "LiLiMacchiavelliZhou2021": "10.1093/rfs/hhab065",
    "LiuMakarovSchoar2023": "10.3386/w31160",
    "LjungqvistWilhelm2003": "10.1111/1540-6261.00543",
    "MakarovSchoar2022": "10.1353/eca.2022.0014",
    "MauroZhou2021": "10.1057/s41308-020-00128-y",
    "MayerPenceSherlund2009": "10.1257/jep.23.1.27",
    "MianSufi2009": "10.1162/qjec.2009.124.4.1449",
    "MianSufiTrebesch2014": "10.1257/mac.6.2.1",
    "MianSufiVerner2017": "10.1093/qje/qjx017",
    "Miller1977": "10.1111/j.1540-6261.1977.tb03317.x",
    "Minsky1977": "10.1080/05775132.1977.11470296",
    "Mishkin1999": "10.1257/jep.13.4.3",
    "MitchenerWeidenmier2008": "10.1017/S0022050708000375",
    "MoenTallman1992": "10.1017/S0022050700011414",
    "Obstfeld1994": "10.3386/w4640",
    "Obstfeld1996": "10.1016/0014-2921(95)00111-5",
    "OfekRichardson2003": "10.1111/1540-6261.00560",
    "OlinerSichel2000": "10.1257/jep.14.4.3",
    "Orphanides2001": "10.1257/aer.91.4.964",
    "PastorVeronesi2006": "10.1016/j.jfineco.2005.05.009",
    "PhillipsShiYu2015": "10.1111/iere.12132",
    "RadeletSachs1998": "10.2307/2534670",
    "RameyZubairy2018": "10.1086/696277",
    "ReinhartRogoff2014": "10.1257/aer.104.5.50",
    "ReinhartSbrancia2015": "10.1093/epolic/eiv003",
    "RichardsonTroost2009": "10.1086/649603",
    "RogoffYang2021": "10.1111/cwe.12360",
    "Romer1990": "10.2307/2937892",
    "Romer1992": "10.1017/S002205070001189X",
    "RomerRomer2017": "10.1257/aer.20150320",
    "SchmidtTimmermannWermers2016": "10.1257/aer.20140678",
    "Schnabel2004": "10.1017/S0022050704002980",
    "SchularickTaylor2012": "10.1257/aer.102.2.1029",
    "Shambaugh2012": "10.1353/eca.2012.0006",
    "Shin2012": "10.1057/imfer.2012.6",
    "ShleiferVishny1997": "10.1111/j.1540-6261.1997.tb03807.x",
    "SinnWollmershauser2012": "10.1007/s10797-012-9236-x",
    "Svensson2017": "10.1016/j.jmoneco.2017.07.004",
    "Taylor2007": "10.3386/w13682",
    "TaylorWilliams2009": "10.1257/mac.1.1.58",
    "TeminVoth2004": "10.1257/0002828043052268",
    "Tirole1985": "10.2307/1913232",
    "Velde2007": "10.1257/aer.97.2.276",
    "VeronesiZingales2010": "10.1016/j.jfineco.2010.03.011",
    "VissingJorgensen2021": "10.1016/j.jmoneco.2021.10.007",
    "Whelan2014": "10.1111/1468-0327.12025",
    "ZettelmeyerTrebeschGulati2013": "10.1111/1468-0327.12014",
}

# Older articles that may have DOIs registered by JSTOR: searched with --search.
SEARCH = {
    "Bernanke1983": "Bernanke Nonmonetary effects of the financial crisis in the propagation of the Great Depression 1983",
    "Bernanke1995": "Bernanke The macroeconomics of the Great Depression: a comparative approach 1995",
    "BernankeGertler1989": "Bernanke Gertler Agency costs, net worth, and business fluctuations 1989",
    "CalomirisKahn1991": "Calomiris Kahn The role of demandable debt in structuring optimal banking arrangements 1991",
    "CalvoServicing1988": "Calvo Servicing the public debt: the role of expectations 1988",
    "Miron1986": "Miron Financial panics, the seasonality of the nominal interest rate, and the founding of the Fed 1986",
    "MorrisShin1998": "Morris Shin Unique equilibrium in a model of self-fulfilling currency attacks 1998",
    "Mundell1961": "Mundell A theory of optimum currency areas 1961",
    "Shiller1981": "Shiller Do stock prices move too much to be justified by subsequent changes in dividends 1981",
    "StiglitzWeiss1981": "Stiglitz Weiss Credit rationing in markets with imperfect information 1981",
    "Ball2018": "Ball The Fed and Lehman Brothers setting the record straight 2018",
    "Wicker1996": "Wicker The banking panics of the Great Depression 1996",
    "Bignon2012": "10.1111/j.1468-0289.2011.00606.x",
    "BordoRockoff1996": "10.1017/S0022050700016491",
    "ColeKehoe2000": "10.1111/1467-937X.00123",
    "FernaldHallStockWatson2017": "10.1353/eca.2017.0000",
    "MauroZhou2021": "10.1057/s41308-020-00128-y",
    "MitchenerWeidenmier2008": "10.1017/S0022050708000375",
    "MoenTallman1992": "10.1017/S0022050700011414",
    "SinnWollmershauser2012": "10.1007/s10797-012-9236-x",
    "Whelan2014": "10.1111/1468-0327.12025",
}

MANUAL = r"""

@incollection{BernankeGertlerGilchrist1999,
  author = {Bernanke, Ben S. and Gertler, Mark and Gilchrist, Simon},
  title = {The Financial Accelerator in a Quantitative Business Cycle Framework},
  booktitle = {Handbook of Macroeconomics},
  editor = {Taylor, John B. and Woodford, Michael},
  volume = {1C},
  publisher = {Elsevier},
  address = {Amsterdam},
  pages = {1341--1393},
  year = {1999},
  doi = {10.1016/S1574-0048(99)10034-X}
}
@incollection{MorrisShin2003,
  author = {Morris, Stephen and Shin, Hyun Song},
  title = {Global Games: Theory and Applications},
  booktitle = {Advances in Economics and Econometrics: Theory and Applications, Eighth World Congress},
  editor = {Dewatripont, Mathias and Hansen, Lars Peter and Turnovsky, Stephen J.},
  volume = {1},
  publisher = {Cambridge University Press},
  address = {Cambridge},
  pages = {56--114},
  year = {2003},
  doi = {10.1017/CBO9780511610240.004}
}
@article{Bernanke1983,
  author = {Bernanke, Ben S.},
  title = {Nonmonetary Effects of the Financial Crisis in the Propagation of the Great Depression},
  journal = {American Economic Review},
  volume = {73},
  number = {3},
  pages = {257--276},
  year = {1983}
}
@article{BernankeGertler1989,
  author = {Bernanke, Ben S. and Gertler, Mark},
  title = {Agency Costs, Net Worth, and Business Fluctuations},
  journal = {American Economic Review},
  volume = {79},
  number = {1},
  pages = {14--31},
  year = {1989}
}
@article{CalomirisKahn1991,
  author = {Calomiris, Charles W. and Kahn, Charles M.},
  title = {The Role of Demandable Debt in Structuring Optimal Banking Arrangements},
  journal = {American Economic Review},
  volume = {81},
  number = {3},
  pages = {497--513},
  year = {1991}
}
@article{CalvoServicing1988,
  author = {Calvo, Guillermo A.},
  title = {Servicing the Public Debt: The Role of Expectations},
  journal = {American Economic Review},
  volume = {78},
  number = {4},
  pages = {647--661},
  year = {1988}
}
@article{Miron1986,
  author = {Miron, Jeffrey A.},
  title = {Financial Panics, the Seasonality of the Nominal Interest Rate, and the Founding of the Fed},
  journal = {American Economic Review},
  volume = {76},
  number = {1},
  pages = {125--140},
  year = {1986}
}
@article{MorrisShin1998,
  author = {Morris, Stephen and Shin, Hyun Song},
  title = {Unique Equilibrium in a Model of Self-Fulfilling Currency Attacks},
  journal = {American Economic Review},
  volume = {88},
  number = {3},
  pages = {587--597},
  year = {1998}
}
@article{Mundell1961,
  author = {Mundell, Robert A.},
  title = {A Theory of Optimum Currency Areas},
  journal = {American Economic Review},
  volume = {51},
  number = {4},
  pages = {657--665},
  year = {1961}
}
@article{Shiller1981,
  author = {Shiller, Robert J.},
  title = {Do Stock Prices Move Too Much to Be Justified by Subsequent Changes in Dividends?},
  journal = {American Economic Review},
  volume = {71},
  number = {3},
  pages = {421--436},
  year = {1981}
}
@article{StiglitzWeiss1981,
  author = {Stiglitz, Joseph E. and Weiss, Andrew},
  title = {Credit Rationing in Markets with Imperfect Information},
  journal = {American Economic Review},
  volume = {71},
  number = {3},
  pages = {393--410},
  year = {1981}
}
@book{AdmatiHellwig2013,
  author = {Admati, Anat and Hellwig, Martin},
  title = {The Bankers' New Clothes: What's Wrong with Banking and What to Do about It},
  publisher = {Princeton University Press},
  address = {Princeton, NJ},
  year = {2013}
}
@techreport{BIS2022Crypto,
  author = {{Bank for International Settlements}},
  title = {The future monetary system},
  institution = {Bank for International Settlements},
  type = {Annual Economic Report},
  number = {Chapter III},
  year = {2022},
  url = {https://www.bis.org/publ/arpdf/ar2022e3.htm}
}
@book{Bagehot1873,
  author = {Bagehot, Walter},
  title = {Lombard Street: A Description of the Money Market},
  publisher = {Henry S. King and Co.},
  address = {London},
  year = {1873}
}
@techreport{BankofEngland2022,
  author = {{Bank of England}},
  title = {Financial Stability Report, December 2022},
  institution = {Bank of England},
  year = {2022},
  url = {https://www.bankofengland.co.uk/financial-stability-report/2022/december-2022}
}
@misc{Bernanke2005,
  author = {Bernanke, Ben S.},
  title = {The Global Saving Glut and the {U.S.} Current Account Deficit},
  howpublished = {Sandridge Lecture, Virginia Association of Economists, Richmond, 10 March 2005},
  year = {2005},
  url = {https://www.federalreserve.gov/boarddocs/speeches/2005/200503102/}
}
@misc{Bernanke2010,
  author = {Bernanke, Ben S.},
  title = {Monetary Policy and the Housing Bubble},
  howpublished = {Speech at the Annual Meeting of the American Economic Association, Atlanta, 3 January 2010},
  year = {2010},
  url = {https://www.federalreserve.gov/newsevents/speech/bernanke20100103a.htm}
}
@book{Bernanke2015,
  author = {Bernanke, Ben S.},
  title = {The Courage to Act: A Memoir of a Crisis and Its Aftermath},
  publisher = {W. W. Norton},
  address = {New York},
  year = {2015}
}
@book{Bernanke2022,
  author = {Bernanke, Ben S.},
  title = {21st Century Monetary Policy: The Federal Reserve from the Great Inflation to {COVID}-19},
  publisher = {W. W. Norton},
  address = {New York},
  year = {2022}
}
@article{BernankeGertler1999,
  author = {Bernanke, Ben S. and Gertler, Mark},
  title = {Monetary Policy and Asset Price Volatility},
  journal = {Federal Reserve Bank of Kansas City Economic Review},
  volume = {84},
  number = {4},
  pages = {17--51},
  year = {1999}
}
@book{Bloomfield1959,
  author = {Bloomfield, Arthur I.},
  title = {Monetary Policy under the International Gold Standard: 1880-1914},
  publisher = {Federal Reserve Bank of New York},
  address = {New York},
  year = {1959}
}
@book{BordoEichengreen1993,
  editor = {Bordo, Michael D. and Eichengreen, Barry},
  title = {A Retrospective on the {Bretton Woods} System: Lessons for International Monetary Reform},
  publisher = {University of Chicago Press},
  address = {Chicago},
  year = {1993}
}
@techreport{BorioLowe2002,
  author = {Borio, Claudio and Lowe, Philip},
  title = {Asset Prices, Financial and Monetary Stability: Exploring the Nexus},
  institution = {Bank for International Settlements},
  type = {BIS Working Paper},
  number = {114},
  year = {2002}
}
@book{BrunerCarr2007,
  author = {Bruner, Robert F. and Carr, Sean D.},
  title = {The Panic of 1907: Lessons Learned from the Market's Perfect Storm},
  publisher = {John Wiley and Sons},
  address = {Hoboken, NJ},
  year = {2007}
}
@misc{CBC2025Stablecoins,
  author = {{Reuters}},
  title = {Trump signs law to create regulatory regime for stablecoins},
  howpublished = {CBC News, 18 July 2025},
  year = {2025},
  url = {https://www.cbc.ca/lite/story/1.7588951}
}
@book{CalomirisHaber2014,
  author = {Calomiris, Charles W. and Haber, Stephen H.},
  title = {Fragile by Design: The Political Origins of Banking Crises and Scarce Credit},
  publisher = {Princeton University Press},
  address = {Princeton, NJ},
  year = {2014}
}
@article{CurryShibut2000,
  author = {Curry, Timothy and Shibut, Lynn},
  title = {The Cost of the Savings and Loan Crisis: Truth and Consequences},
  journal = {FDIC Banking Review},
  volume = {13},
  number = {2},
  pages = {26--35},
  year = {2000}
}
@techreport{Duffie2020,
  author = {Duffie, Darrell},
  title = {Still the World's Safe Haven? Redesigning the {U.S.} Treasury Market after the {COVID}-19 Crisis},
  institution = {Hutchins Center on Fiscal and Monetary Policy, Brookings Institution},
  type = {Working Paper},
  number = {62},
  year = {2020}
}
@book{Eichengreen1992,
  author = {Eichengreen, Barry},
  title = {Golden Fetters: The Gold Standard and the Great Depression, 1919-1939},
  publisher = {Oxford University Press},
  address = {New York},
  year = {1992}
}
@book{Eichengreen2008,
  author = {Eichengreen, Barry},
  title = {Globalizing Capital: A History of the International Monetary System},
  edition = {2nd},
  publisher = {Princeton University Press},
  address = {Princeton, NJ},
  year = {2008}
}
@misc{EichengreenORourke2010,
  author = {Eichengreen, Barry and O'Rourke, Kevin H.},
  title = {A Tale of Two Depressions: What Do the New Data Tell Us?},
  howpublished = {VoxEU column, 8 March 2010},
  year = {2010},
  url = {https://cepr.org/voxeu/columns/tale-two-depressions-what-do-new-data-tell-us-february-2010-update}
}
@techreport{FCIC2011,
  author = {{Financial Crisis Inquiry Commission}},
  title = {The Financial Crisis Inquiry Report},
  institution = {U.S. Government Printing Office},
  address = {Washington, DC},
  year = {2011}
}
@book{FDIC1997,
  author = {{Federal Deposit Insurance Corporation}},
  title = {History of the Eighties: Lessons for the Future},
  publisher = {FDIC},
  address = {Washington, DC},
  year = {1997}
}
@techreport{FSB2021TBTF,
  author = {{Financial Stability Board}},
  title = {Evaluation of the Effects of Too-Big-To-Fail Reforms: Final Report},
  institution = {Financial Stability Board},
  year = {2021}
}
@techreport{FSB2024AI,
  author = {{Financial Stability Board}},
  title = {The Financial Stability Implications of Artificial Intelligence},
  institution = {Financial Stability Board},
  year = {2024}
}
@techreport{FSB2024NBFI,
  author = {{Financial Stability Board}},
  title = {Global Monitoring Report on Non-Bank Financial Intermediation 2024},
  institution = {Financial Stability Board},
  year = {2024}
}
@techreport{FederalReserve2023SVB,
  author = {{Board of Governors of the Federal Reserve System}},
  title = {Review of the Federal Reserve's Supervision and Regulation of {Silicon Valley Bank}},
  institution = {Board of Governors of the Federal Reserve System},
  year = {2023}
}
@book{FriedmanSchwartz1963,
  author = {Friedman, Milton and Schwartz, Anna J.},
  title = {A Monetary History of the United States, 1867-1960},
  publisher = {Princeton University Press},
  address = {Princeton, NJ},
  year = {1963}
}
@misc{GENIUSAct2025,
  author = {{United States Congress}},
  title = {Guiding and Establishing National Innovation for {U.S.} Stablecoins Act ({GENIUS} Act), Public Law 119-27},
  year = {2025},
  url = {https://www.congress.gov/bill/119th-congress/senate-bill/1582}
}
@article{GagnonRaskinRemacheSack2011,
  author = {Gagnon, Joseph and Raskin, Matthew and Remache, Julie and Sack, Brian},
  title = {The Financial Market Effects of the {Federal Reserve}'s Large-Scale Asset Purchases},
  journal = {International Journal of Central Banking},
  volume = {7},
  number = {1},
  pages = {3--43},
  year = {2011}
}
@book{GennaioliShleifer2018,
  author = {Gennaioli, Nicola and Shleifer, Andrei},
  title = {A Crisis of Beliefs: Investor Psychology and Financial Fragility},
  publisher = {Princeton University Press},
  address = {Princeton, NJ},
  year = {2018}
}
@article{GoldbergKennedyMiu2011,
  author = {Goldberg, Linda S. and Kennedy, Craig and Miu, Jason},
  title = {Central Bank Dollar Swap Lines and Overseas Dollar Funding Costs},
  journal = {Federal Reserve Bank of New York Economic Policy Review},
  volume = {17},
  number = {1},
  pages = {3--20},
  year = {2011}
}
@book{Goldgar2007,
  author = {Goldgar, Anne},
  title = {Tulipmania: Money, Honor, and Knowledge in the Dutch Golden Age},
  publisher = {University of Chicago Press},
  address = {Chicago},
  year = {2007}
}
@book{Gorton2010,
  author = {Gorton, Gary B.},
  title = {Slapped by the Invisible Hand: The Panic of 2007},
  publisher = {Oxford University Press},
  address = {New York},
  year = {2010}
}
@article{GortonZhang2023,
  author = {Gorton, Gary B. and Zhang, Jeffery Y.},
  title = {Taming Wildcat Stablecoins},
  journal = {University of Chicago Law Review},
  volume = {90},
  number = {3},
  pages = {909--971},
  year = {2023}
}
@techreport{IMF2024GFSR,
  author = {{International Monetary Fund}},
  title = {Global Financial Stability Report, April 2024: The Last Mile: Financial Vulnerabilities and Risks},
  institution = {International Monetary Fund},
  address = {Washington, DC},
  year = {2024},
  note = {Chapter 2: The rise and risks of private credit}
}
@book{Kane1989,
  author = {Kane, Edward J.},
  title = {The {S\&L} Insurance Mess: How Did It Happen?},
  publisher = {Urban Institute Press},
  address = {Washington, DC},
  year = {1989}
}
@incollection{KaplanRodrik2002,
  author = {Kaplan, Ethan and Rodrik, Dani},
  title = {Did the {Malaysian} Capital Controls Work?},
  booktitle = {Preventing Currency Crises in Emerging Markets},
  editor = {Edwards, Sebastian and Frankel, Jeffrey A.},
  publisher = {University of Chicago Press},
  address = {Chicago},
  pages = {393--440},
  year = {2002}
}
@book{Kindleberger1978,
  author = {Kindleberger, Charles P.},
  title = {Manias, Panics, and Crashes: A History of Financial Crises},
  publisher = {Basic Books},
  address = {New York},
  year = {1978},
  note = {Seventh edition with Robert Z. Aliber, Palgrave Macmillan, 2015}
}
@book{Koo2009,
  author = {Koo, Richard C.},
  title = {The Holy Grail of Macroeconomics: Lessons from {Japan}'s Great Recession},
  edition = {Revised},
  publisher = {John Wiley and Sons},
  address = {Singapore},
  year = {2009}
}
@techreport{LaevenValencia2026,
  author = {Laeven, Luc and Valencia, Fabi{\'a}n},
  title = {Systemic Banking Crises Database: 1970-2025},
  institution = {International Monetary Fund},
  type = {IMF Working Paper},
  number = {26/94},
  year = {2026},
  url = {https://www.imf.org/en/Publications/WP}
}
@book{MianSufi2014,
  author = {Mian, Atif and Sufi, Amir},
  title = {House of Debt: How They (and You) Caused the Great Recession, and How We Can Prevent It from Happening Again},
  publisher = {University of Chicago Press},
  address = {Chicago},
  year = {2014}
}
@book{Minsky1986,
  author = {Minsky, Hyman P.},
  title = {Stabilizing an Unstable Economy},
  publisher = {Yale University Press},
  address = {New Haven, CT},
  year = {1986}
}
@article{PozsarAdrianAshcraftBoesky2013,
  author = {Pozsar, Zoltan and Adrian, Tobias and Ashcraft, Adam and Boesky, Hayley},
  title = {Shadow Banking},
  journal = {Federal Reserve Bank of New York Economic Policy Review},
  volume = {19},
  number = {2},
  pages = {1--16},
  year = {2013}
}
@book{ReinhartRogoff2009,
  author = {Reinhart, Carmen M. and Rogoff, Kenneth S.},
  title = {This Time Is Different: Eight Centuries of Financial Folly},
  publisher = {Princeton University Press},
  address = {Princeton, NJ},
  year = {2009}
}
@inproceedings{Rey2013,
  author = {Rey, H{\'e}l{\`e}ne},
  title = {Dilemma not Trilemma: The Global Financial Cycle and Monetary Policy Independence},
  booktitle = {Global Dimensions of Unconventional Monetary Policy, Economic Policy Symposium, Jackson Hole},
  publisher = {Federal Reserve Bank of Kansas City},
  pages = {285--333},
  year = {2013}
}
@book{Sachs1989,
  editor = {Sachs, Jeffrey D.},
  title = {Developing Country Debt and the World Economy},
  publisher = {University of Chicago Press},
  address = {Chicago},
  year = {1989}
}
@book{Sprague1910,
  author = {Sprague, O. M. W.},
  title = {History of Crises under the National Banking System},
  publisher = {National Monetary Commission, U.S. Government Printing Office},
  address = {Washington, DC},
  year = {1910}
}
@book{Stiglitz2002,
  author = {Stiglitz, Joseph E.},
  title = {Globalization and Its Discontents},
  publisher = {W. W. Norton},
  address = {New York},
  year = {2002}
}
@book{Temin1976,
  author = {Temin, Peter},
  title = {Did Monetary Forces Cause the Great Depression?},
  publisher = {W. W. Norton},
  address = {New York},
  year = {1976}
}
@book{Thornton1802,
  author = {Thornton, Henry},
  title = {An Enquiry into the Nature and Effects of the Paper Credit of Great Britain},
  publisher = {J. Hatchard},
  address = {London},
  year = {1802}
}
@book{Triffin1960,
  author = {Triffin, Robert},
  title = {Gold and the Dollar Crisis: The Future of Convertibility},
  publisher = {Yale University Press},
  address = {New Haven, CT},
  year = {1960}
}
@article{Vasicek2002,
  author = {Vasicek, Oldrich},
  title = {The Distribution of Loan Portfolio Value},
  journal = {Risk},
  volume = {15},
  number = {12},
  pages = {160--162},
  year = {2002}
}
"""


def _norm(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower().replace(" ", "").replace("-", "").replace("'", "")


def crossref(doi):
    url = "https://api.crossref.org/works/" + urllib.parse.quote(doi)
    for attempt in range(7):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.load(r)["message"]
        except urllib.error.HTTPError as e:
            if e.code == 404 or attempt == 6:
                return {"error": str(e)}
            time.sleep(5 * (attempt + 1))     # 429: back off
        except Exception as e:  # other transient errors
            if attempt == 6:
                return {"error": str(e)}
            time.sleep(3 * (attempt + 1))


def tex(s):
    s = html.unescape(s or "").replace("$$", "$")
    s = re.sub(r"<(/?)(i|b|sub|sup|em|scp)>", "", s)
    s = s.replace("&amp;", "\\&").replace("&", "\\&").replace("%", "\\%")
    return re.sub(r"\s+", " ", s).strip()


def to_bibtex(key, doi, m):
    kind = m.get("type")
    authors = m.get("author", []) or m.get("editor", [])
    names = " and ".join(f"{a.get('family', '')}, {a.get('given', '')}".strip(", ") for a in authors)
    year = None
    for fld in ("published-print", "journal-issue", "issued"):
        src = m.get(fld, {})
        if fld == "journal-issue":
            src = src.get("published-print", {})
        parts = src.get("date-parts", [[None]]) if src else [[None]]
        if parts and parts[0] and parts[0][0]:
            year = parts[0][0]
            break
    title = tex((m.get("title") or [""])[0]).rstrip("*").strip()
    container = tex((m.get("container-title") or [""])[0])
    fields = {"author": names, "title": "{" + title + "}", "year": year, "doi": doi}
    if kind in ("journal-article", "proceedings-article"):
        entry = "article"
        fields.update(journal=container, volume=m.get("volume"), number=m.get("issue"),
                      pages=(m.get("page") or "").replace("-", "--"))
    elif kind in ("book-chapter",):
        entry = "incollection"
        fields.update(booktitle=container, publisher=m.get("publisher"), pages=(m.get("page") or "").replace("-", "--"))
    elif kind in ("report", "posted-content", "report-component"):
        entry = "techreport"
        fields.update(institution=m.get("publisher") or container, type="Working Paper",
                      number=doi.split("/w")[-1] if "10.3386" in doi else None)
        if "10.3386" in doi:
            fields["institution"] = "National Bureau of Economic Research"
    else:
        entry = "misc"
        fields.update(howpublished=container or m.get("publisher"))
    body = ",\n".join(f"  {k} = {{{v}}}" if not str(v).startswith("{") else f"  {k} = {v}"
                      for k, v in fields.items() if v not in (None, ""))
    return f"@{entry}{{{key},\n{body}\n}}", year, authors


def main():
    if "--search" in sys.argv:
        only = [a for a in sys.argv[1:] if not a.startswith("--")]
        for key, q in SEARCH.items():
            if only and key not in only:
                continue
            url = "https://api.crossref.org/works?rows=3&query.bibliographic=" + urllib.parse.quote(q)
            for attempt in range(5):
                try:
                    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                        items = json.load(r)["message"]["items"]
                    break
                except Exception:
                    time.sleep(5 * (attempt + 1))
            time.sleep(1.5)
            print(key)
            for it in items:
                print("   ", it.get("DOI"), (it.get("title") or [""])[0][:80], it.get("issued", {}).get("date-parts"))
        return
    with ThreadPoolExecutor(3) as ex:
        records = dict(zip(DOIS, ex.map(crossref, DOIS.values())))
    entries, problems, overridden = [], [], []
    for key, doi in DOIS.items():
        m = records[key]
        if "error" in m:
            problems.append(f"{key}: {doi} not found ({m['error']})")
            continue
        bib, year, authors = to_bibtex(key, doi, m)
        key_year_ = int(re.search(r"(\d{4})", key).group(1))
        if year is not None and abs(int(year) - key_year_) == 1:
            # Crossref dates online-first publication; use the issue year conventionally cited.
            bib = bib.replace(f"year = {{{year}}}", f"year = {{{key_year_}}}")
            overridden.append(f"{key}: {year} -> {key_year_}")
            year = key_year_
        surname = _norm(authors[0].get("family", "")).split(".")[-1] if authors else ""
        key_year = int(re.search(r"(\d{4})", key).group(1))
        if not surname or surname[:5] not in _norm(key):
            problems.append(f"{key}: first author '{surname}' not in key ({doi})")
        if year is None or abs(int(year) - key_year) > 1:
            problems.append(f"{key}: Crossref year {year} vs key {key_year} ({doi})")
        entries.append(bib)
    out = ROOT / "references.bib"
    header = "% Generated by scripts/make_bib.py. Journal entries come from Crossref records.\n\n"
    out.write_text(header + "\n\n".join(entries) + "\n" + MANUAL)
    print(f"{len(entries)} Crossref entries, manual entries appended; {len(problems)} problems")
    for p in problems:
        print("  ", p)
    print("Years set to the issue year:", "; ".join(overridden))


if __name__ == "__main__":
    main()

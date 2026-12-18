PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX wd: <http://www.wikidata.org/entity/>

WITH <http://example.org/g1>
INSERT {
	?s wdt:P1566 wd:Q140
} WHERE {
	?s wdt:P685 ?geneId
}

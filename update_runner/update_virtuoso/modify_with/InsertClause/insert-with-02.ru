PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX wd: <http://www.wikidata.org/entity/>

WITH <http://example.org/g1>
INSERT {
	?s wdt:P580 "2020"
} WHERE {
	?s wdt:P31 ?classification
}

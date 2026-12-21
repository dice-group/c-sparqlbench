PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX wd: <http://www.wikidata.org/entity/>

WITH <http://example.org/g1>
INSERT {
	?subject wdt:P244 ?object
} WHERE {
	?subject wdt:P846 ?object
}

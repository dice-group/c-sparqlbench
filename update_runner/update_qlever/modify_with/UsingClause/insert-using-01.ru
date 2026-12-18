PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX wd: <http://www.wikidata.org/entity/>

INSERT {
  GRAPH <http://example.org/default> { ?s wdt:P244 ?uniprotId }
}
USING <http://example.org/g01>
USING <http://example.org/g02>
WHERE {
  ?s wdt:P846 ?uniprotId
}

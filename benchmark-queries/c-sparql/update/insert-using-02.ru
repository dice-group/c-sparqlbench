PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX wd: <http://www.wikidata.org/entity/>

INSERT {
  GRAPH <http://example.org/default> { ?s wdt:P1566 "benchmark" }
}
USING <http://example.org/g03>
WHERE {
  ?s wdt:P685 ?geneId
}

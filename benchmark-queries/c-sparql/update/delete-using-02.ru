PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX wd: <http://www.wikidata.org/entity/>

DELETE {
  GRAPH <http://example.org/g02> { ?s ?p ?o }
}
USING <http://example.org/g02>
WHERE {
  ?s wdt:P685 ?ncbiId .
  ?s ?p ?o
}

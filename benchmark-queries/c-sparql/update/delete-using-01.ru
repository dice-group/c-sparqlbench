PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX wd: <http://www.wikidata.org/entity/>

DELETE {
  GRAPH <http://example.org/g01> { ?s ?p ?o }
}
USING <http://example.org/g01>
WHERE {
  ?s wdt:P31 wd:Q16521 .
  ?s ?p ?o
}

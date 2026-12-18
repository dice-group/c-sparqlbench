# DELETE DATA - Delete triples from named graph

PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

DELETE DATA {
    GRAPH <http://example.org/g1> {
        wd:Q42 rdfs:label "Douglas Adams"@en .
        wd:Q42 wdt:P31 wd:Q5 .
    }
}

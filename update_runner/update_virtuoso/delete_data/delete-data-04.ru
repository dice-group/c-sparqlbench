# DELETE DATA - Delete triples from named graph G2

PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

DELETE DATA {
    GRAPH <http://example.org/g2> {
        wd:Q145 rdfs:label "United Kingdom"@en .
        wd:Q145 wdt:P31 wd:Q6256 .
    }
}

# INSERT DATA - Insert into named graph

PREFIX wd: <http://www.wikidata.org/entity/>
PREFIX wdt: <http://www.wikidata.org/prop/direct/>
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>

INSERT DATA {
    GRAPH <http://example.org/g1> {
        wd:Q5 rdfs:label "Human"@en ;
              wdt:P31 wd:Q6581097 .
        wd:Q42 rdfs:label "Douglas Adams"@en ;
               wdt:P31 wd:Q5 .
    }
}

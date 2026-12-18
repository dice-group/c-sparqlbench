JAVA="/upb/users/h/hashim/profiles/unix/cs/jena-wikidata-truthy/java/bin/java"

FUSEKI="/upb/users/h/hashim/profiles/unix/cs/jena-wikidata-truthy/apache-jena-fuseki-6.2.0"

nohup "$JAVA" \
  -Xms8G \
  -Xmx512G \
  -Dlog4j.configurationFile="$FUSEKI/log4j2.properties" \
  -cp "$FUSEKI/fuseki-server.jar" \
  org.apache.jena.fuseki.main.cmds.FusekiServerUICmd \
  --loc=/upb/users/h/hashim/profiles/unix/cs/tdb2-wikidata-truthy \
  --port=3030 \
  --timeout=300000 \
  /wikidata \
  > ~/FUSEKI/fuseki-wikidata.log 2>&1 &

echo "New Fuseki PID: $!"

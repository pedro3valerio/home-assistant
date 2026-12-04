#!/usr/bin/env ruby

require "yaml"

root = File.expand_path("..", __dir__)
compose = YAML.load_file(File.join(root, "docker-compose.yml"))
services = compose.fetch("services", {})

abort "missing .env.example" unless File.file?(File.join(root, ".env.example"))
abort "missing influxdb_token secret contract" unless File.read(File.join(root, "secrets.example.yaml")).match?(/^influxdb_token:/)
abort "missing .env ignore rule" unless File.read(File.join(root, ".gitignore")).match?(/^\.env$/)

env_example = File.read(File.join(root, ".env.example"))
required_env = %w[
  INFLUXDB_INIT_USERNAME
  INFLUXDB_INIT_PASSWORD
  INFLUXDB_INIT_ADMIN_TOKEN
  INFLUXDB_GRAFANA_TOKEN
  GRAFANA_ADMIN_USER
  GRAFANA_ADMIN_PASSWORD
  NODE_RED_CREDENTIAL_SECRET
]
missing_env = required_env.reject { |name| env_example.match?(/^#{Regexp.escape(name)}=/) }
abort "missing env contract: #{missing_env.join(', ')}" unless missing_env.empty?

if ARGV == ["--secrets"]
  puts "observability secret contract: OK"
  exit
end

required_services = %w[homeassistant nodered influxdb grafana]
missing_services = required_services.reject { |name| services.key?(name) }
abort "missing services: #{missing_services.join(', ')}" unless missing_services.empty?

expected_images = {
  "nodered" => "nodered/node-red:5.0.10-24",
  "influxdb" => "influxdb:2.7.12",
  "grafana" => "grafana/grafana:13.3.2",
}
expected_images.each do |service, image|
  abort "#{service} image is not pinned" unless services.fetch(service).fetch("image") == image
end

abort "Node-RED port missing" unless services.fetch("nodered").fetch("ports", []).include?("1880:1880")
abort "Grafana port missing" unless services.fetch("grafana").fetch("ports", []).include?("3000:3000")
abort "InfluxDB must not publish a host port" if services.fetch("influxdb").key?("ports")

required_mounts = {
  "nodered" => "/data",
  "influxdb" => "/var/lib/influxdb2",
  "grafana" => "/var/lib/grafana",
}
required_mounts.each do |service, target|
  mounts = services.fetch(service).fetch("volumes", [])
  abort "#{service} volume #{target} missing" unless mounts.any? { |mount| mount.to_s.end_with?(":#{target}") }
end
abort "InfluxDB config volume missing" unless services.fetch("influxdb").fetch("volumes", []).any? { |mount| mount.to_s.end_with?(":/etc/influxdb2") }
abort "Grafana provisioning mount missing" unless services.fetch("grafana").fetch("volumes", []).any? { |mount| mount.to_s.include?("./grafana/provisioning:/etc/grafana/provisioning:ro") }
abort "Node-RED settings mount missing" unless services.fetch("nodered").fetch("volumes", []).include?("./nodered/settings.js:/data/settings.js:ro")
abort "Node-RED credential secret wiring missing" unless File.file?(File.join(root, "nodered/settings.js")) && File.read(File.join(root, "nodered/settings.js")).include?("credentialSecret: process.env.NODE_RED_CREDENTIAL_SECRET")

declared_volumes = compose.fetch("volumes", {}).keys
%w[nodered_data influxdb_data influxdb_config grafana_data].each do |volume|
  abort "missing named volume #{volume}" unless declared_volumes.include?(volume)
end

services.each do |service, definition|
  next unless %w[homeassistant nodered influxdb grafana].include?(service)
  attached_networks = definition.fetch("networks", [])
  attached_networks = attached_networks.keys if attached_networks.is_a?(Hash)
  abort "#{service} is not on the observability network" unless attached_networks.include?("homeassistant_observability")
end

network_names = compose.fetch("networks", {}).keys
abort "missing observability network" unless network_names.include?("homeassistant_observability")

if ARGV == ["--compose"]
  puts "observability Compose contract: OK"
  exit
end

configuration = File.read(File.join(root, "configuration.yaml"))
abort "missing Home Assistant influxdb block" unless configuration.match?(/^influxdb:/)
{
  "api_version" => "api_version: 2",
  "host" => "host: influxdb",
  "port" => "port: 8086",
  "ssl" => "ssl: false",
  "organization" => "organization: homeassistant",
  "bucket" => "bucket: home_assistant",
  "token" => "token: !secret influxdb_token",
  "precision" => "precision: s",
}.each do |name, fragment|
  abort "missing InfluxDB #{name} setting" unless configuration.include?(fragment)
end
%w[sensor binary_sensor climate cover light switch vacuum weather sun].each do |domain|
  abort "missing InfluxDB include domain #{domain}" unless configuration.include?("- #{domain}")
end

if ARGV == ["--influxdb"]
  puts "Home Assistant InfluxDB contract: OK"
  exit
end

abort "missing Grafana datasource provisioning" unless File.file?(File.join(root, "grafana/provisioning/datasources/influxdb.yml"))

provisioning = YAML.load_file(File.join(root, "grafana/provisioning/datasources/influxdb.yml"))
datasource = provisioning.fetch("datasources").find { |entry| entry["name"] == "Home Assistant InfluxDB" }
abort "missing Home Assistant Grafana datasource" unless datasource
abort "Grafana datasource must use proxy access" unless datasource["access"] == "proxy"
abort "Grafana datasource URL must use the InfluxDB service" unless datasource["url"] == "http://influxdb:8086"
abort "Grafana datasource must use Flux" unless datasource.fetch("jsonData")["version"] == "Flux"
abort "Grafana datasource organization must use the Compose variable" unless datasource.fetch("jsonData")["organization"] == "$INFLUXDB_ORG"
abort "Grafana datasource bucket must use the Compose variable" unless datasource.fetch("jsonData")["defaultBucket"] == "$INFLUXDB_BUCKET"
abort "Grafana datasource token must use the Compose variable" unless datasource.fetch("secureJsonData")["token"] == "$INFLUXDB_GRAFANA_TOKEN"
abort "Grafana datasource must be prunable" unless provisioning["prune"] == true

readme = File.read(File.join(root, "README.md"))
["docker compose config --quiet", "docker compose up -d --wait", "http://<host>:1880", "http://<host>:3000", "influxdb_token"].each do |fragment|
  abort "README missing #{fragment}" unless readme.include?(fragment)
end
abort "README must document Node-RED Home Assistant token setup" unless readme.match?(/token.*Node-RED|Node-RED.*token/i)
abort "README must document Grafana datasource verification" unless readme.match?(/datasource.*Grafana|Grafana.*datasource/i)
abort "README must keep runtime flows/dashboards out of Git" unless readme.match?(/flows.*dashboards|dashboards.*flows/i)

puts "observability stack contract: OK"

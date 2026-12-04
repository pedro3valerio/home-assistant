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

abort "missing Grafana datasource provisioning" unless File.file?(File.join(root, "grafana/provisioning/datasources/influxdb.yml"))

network_names = compose.fetch("networks", {}).keys
abort "missing observability network" unless network_names.include?("homeassistant_observability")

puts "observability stack contract: OK"

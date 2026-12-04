#!/usr/bin/env ruby

require "json"
require "tmpdir"
require_relative "sync_awesome_ha_dashboard"

Dir.mktmpdir("awesome-ha-dashboard-test") do |directory|
  source_path = File.join(directory, "source.json")
  runtime_path = File.join(directory, "runtime.json")
  source = {
    "resources" => [{"url" => "/local/custom_lovelace/test.js", "type" => "module"}],
    "kiosk_mode" => {"mobile_settings" => {"hide_header" => true, "hide_sidebar" => true}},
    "views" => [{"title" => "Awesome HA", "path" => "awesome-ha", "sections" => []}],
  }
  runtime = {
    "data" => {
      "config" => {
        "views" => [{"title" => "Existing", "path" => "existing", "sections" => []}],
      },
    },
  }
  File.write(source_path, JSON.pretty_generate(source))
  File.write(runtime_path, JSON.pretty_generate(runtime))

  2.times { AwesomeHADashboardSync.sync(source_path, runtime_path) }
  result = JSON.parse(File.read(runtime_path)).fetch("data").fetch("config")
  raise "existing view was not preserved" unless result.fetch("views").any? { |view| view["title"] == "Existing" }
  raise "Awesome HA view was duplicated" unless result.fetch("views").count { |view| view["title"] == "Awesome HA" } == 1
  raise "resources were duplicated" unless result.fetch("resources").length == 1
  raise "kiosk mode was not synced" unless result.dig("kiosk_mode", "mobile_settings", "hide_header") == true
end

puts "Awesome HA dashboard sync contract: OK"

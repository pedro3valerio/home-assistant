#!/usr/bin/env ruby

require "json"
require "tmpdir"
require_relative "sync_awesome_ha_dashboard"

Dir.mktmpdir("awesome-ha-dashboard-test") do |directory|
  source_path = File.join(directory, "source.json")
  runtime_path = File.join(directory, "runtime.json")
  resources_path = File.join(directory, "lovelace_resources")
  source = {
    "resources" => [{"url" => "/local/custom_lovelace/test.js", "type" => "module"}],
    "kiosk_mode" => {"mobile_settings" => {"hide_header" => true, "hide_sidebar" => false}},
    "views" => [
      {"title" => "Cozinha", "path" => "cozinha", "sections" => [{"type" => "grid", "cards" => [{"type" => "heading", "heading" => "Cozinha"}, {"type" => "button", "name" => "Abrir Awesome HA", "tap_action" => {"action" => "navigate", "navigation_path" => "/dashboard-casa/awesome-ha"}}]}]},
      {"title" => "Awesome HA", "path" => "awesome-ha", "sections" => []},
    ],
  }
  runtime = {
    "data" => {
      "config" => {
        "resources" => [
          {"url" => "/local/custom_lovelace/test.js", "type" => "module"},
          {"url" => "/local/legacy.js", "type" => "module"},
        ],
        "kiosk_mode" => {"desktop_settings" => {"hide_header" => false}},
        "views" => [
          {"title" => "Cozinha", "path" => "cozinha", "sections" => [{"type" => "grid", "cards" => [{"type" => "heading", "heading" => "Cozinha"}]}]},
          {"title" => "Existing", "path" => "existing", "sections" => []},
          {"title" => "Old Awesome", "path" => "awesome-ha", "sections" => []},
          {"title" => "Awesome HA", "path" => "keep-this-view", "sections" => []},
        ],
      },
    },
  }
  resources = {
    "version" => 1,
    "minor_version" => 1,
    "key" => "lovelace_resources",
    "data" => {
      "items" => [{"id" => "keep", "type" => "module", "url" => "/local/keep.js"}],
    },
  }
  File.write(source_path, JSON.pretty_generate(source))
  File.write(runtime_path, JSON.pretty_generate(runtime))
  File.write(resources_path, JSON.pretty_generate(resources))

  2.times { AwesomeHADashboardSync.sync(source_path, runtime_path, resources_path) }
  result = JSON.parse(File.read(runtime_path)).fetch("data").fetch("config")
  raise "existing view was not preserved" unless result.fetch("views").any? { |view| view["title"] == "Existing" }
  raise "Awesome HA view was duplicated" unless result.fetch("views").count { |view| view["path"] == "awesome-ha" } == 1
  raise "old Awesome HA view was not replaced" if result.fetch("views").any? { |view| view["title"] == "Old Awesome" }
  raise "independent same-title view was removed" unless result.fetch("views").any? { |view| view["path"] == "keep-this-view" }
  raise "kiosk mode was not synced" unless result.dig("kiosk_mode", "mobile_settings", "hide_header") == true && result.dig("kiosk_mode", "mobile_settings", "hide_sidebar") == false
  raise "desktop kiosk settings were not preserved" unless result.dig("kiosk_mode", "desktop_settings", "hide_header") == false
  raise "dashboard resource list was not removed from runtime config" if result.key?("resources")

  resource_items = JSON.parse(File.read(resources_path)).fetch("data").fetch("items")
  raise "unrelated resources were not preserved" unless resource_items.any? { |item| item["url"] == "/local/keep.js" }
  raise "resources were duplicated" unless resource_items.count { |item| item["url"] == "/local/custom_lovelace/test.js" } == 1
  raise "legacy dashboard resource was not preserved" unless resource_items.any? { |item| item["url"] == "/local/legacy.js" }
  raise "resource IDs were not assigned" unless resource_items.all? { |item| item["id"].is_a?(String) && !item["id"].empty? }
  cozinha = result.fetch("views").find { |view| view["path"] == "cozinha" }
  navigation = cozinha.fetch("sections").flat_map { |section| section.fetch("cards", []) }.find { |card| card["name"] == "Abrir Awesome HA" }
  raise "Cozinha navigation card was not synchronized" unless navigation&.dig("tap_action", "navigation_path") == "/dashboard-casa/awesome-ha"

  missing_path = File.join(directory, "missing-runtime.json")
  begin
    AwesomeHADashboardSync.sync(source_path, missing_path, File.join(directory, "missing-resources"))
    raise "missing runtime did not fail"
  rescue Errno::ENOENT
    # Expected: do not create or mutate resources when runtime storage is absent.
  end
  raise "missing resources storage was created" if File.exist?(File.join(directory, "missing-resources"))
end

puts "Awesome HA dashboard sync contract: OK"

#!/usr/bin/env ruby

require "json"

root = File.expand_path("..", __dir__)
assets = {
  "xiaomi-vacuum-map-card.js" => "v2.4.1",
  "battery-state-card.js" => "v4.3.0",
  "mini-graph-card.js" => "v0.13.0",
  "kiosk-mode.js" => "v16.0.0",
}

assets.each_key do |filename|
  path = File.join(root, "www/custom_lovelace", filename)
  abort "missing Awesome HA asset #{filename}" unless File.file?(path)
  abort "Awesome HA asset #{filename} is empty" unless File.size(path) > 1_000
end

notices_path = File.join(root, "www/custom_lovelace/THIRD_PARTY_NOTICES.md")
abort "missing Awesome HA third-party notices" unless File.file?(notices_path)
notices = File.read(notices_path)
assets.each do |filename, version|
  abort "missing notice for #{filename} #{version}" unless notices.include?(filename) && notices.include?(version)
end

dashboard_path = File.join(root, "dashboards/casa.json")
dashboard = JSON.parse(File.read(dashboard_path))
resources = dashboard.fetch("resources")
expected_resources = assets.keys.map { |filename| "/local/custom_lovelace/#{filename}" }
expected_resources.each do |url|
  abort "missing dashboard resource #{url}" unless resources.any? { |resource| resource.fetch("url") == url && resource.fetch("type") == "module" }
end

mobile_settings = dashboard.fetch("kiosk_mode").fetch("mobile_settings")
abort "kiosk mode must hide the mobile header" unless mobile_settings.fetch("hide_header") == true
abort "kiosk mode must hide the mobile sidebar" unless mobile_settings.fetch("hide_sidebar") == true

awesome_view = dashboard.fetch("views").find { |view| view.fetch("title") == "Awesome HA" }
abort "missing Awesome HA dashboard view" unless awesome_view
card_types = JSON.generate(awesome_view)
%w[custom:xiaomi-vacuum-map-card custom:battery-state-card custom:mini-graph-card].each do |card_type|
  abort "missing dashboard card #{card_type}" unless card_types.include?(card_type)
end
%w[vacuum.jarbas image.hall_jarbas_map].each do |entity_id|
  abort "missing Awesome HA entity #{entity_id}" unless card_types.include?(entity_id)
end

puts "Awesome HA baseline contract: OK"

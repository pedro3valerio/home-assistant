#!/usr/bin/env ruby

require "json"
require "digest"

root = File.expand_path("..", __dir__)
assets = {
  "xiaomi-vacuum-map-card.js" => ["v2.4.1", "6eb544c670480607c75d82321bb5d1932c781098c1f34391084ecefcac23d445"],
  "battery-state-card.js" => ["v4.3.0", "2cb38119fcdc13f614288f72ff77d523d7c3ed340630d8b467c4a46a79ded60f"],
  "mini-graph-card.js" => ["v0.13.0", "4d8b986f3cd693c0f7771d2f5574008bc39c45ecb450aec067906150be2dfabd"],
  "kiosk-mode.js" => ["v16.0.0", "ee5878b391cda9c2b3d1f8a89b045f9b8b63e8f917c2889611cedc7f8009b5c6"],
}

assets.each_key do |filename|
  path = File.join(root, "www/custom_lovelace", filename)
  abort "missing Awesome HA asset #{filename}" unless File.file?(path)
  abort "Awesome HA asset #{filename} is empty" unless File.size(path) > 1_000
end

notices_path = File.join(root, "www/custom_lovelace/THIRD_PARTY_NOTICES.md")
abort "missing Awesome HA third-party notices" unless File.file?(notices_path)
notices = File.read(notices_path)
assets.each do |filename, (version, checksum)|
  path = File.join(root, "www/custom_lovelace", filename)
  abort "missing notice for #{filename} #{version}" unless notices.include?(filename) && notices.include?(version)
  abort "checksum mismatch for #{filename}" unless Digest::SHA256.file(path).hexdigest == checksum && notices.include?(checksum)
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
abort "kiosk mode must preserve mobile sidebar navigation" unless mobile_settings.fetch("hide_sidebar") == false

awesome_view = dashboard.fetch("views").find { |view| view.fetch("title") == "Awesome HA" }
abort "missing Awesome HA dashboard view" unless awesome_view
card_types = JSON.generate(awesome_view)
%w[custom:xiaomi-vacuum-map-card custom:battery-state-card custom:mini-graph-card].each do |card_type|
  abort "missing dashboard card #{card_type}" unless card_types.include?(card_type)
end
%w[vacuum.jarbas camera.hall_jarbas_map].each do |entity_id|
  abort "missing Awesome HA entity #{entity_id}" unless card_types.include?(entity_id)
end
map_card = awesome_view.fetch("sections").flat_map { |section| section.fetch("cards") }.find { |card| card["type"] == "custom:xiaomi-vacuum-map-card" }
abort "Awesome HA map card must use the authenticated camera entity" unless map_card.dig("map_source", "camera") == "camera.hall_jarbas_map"
abort "Awesome HA map card must use the live map calibration entity" unless map_card.dig("calibration_source", "entity") == "image.hall_jarbas_map" && map_card.dig("calibration_source", "attribute") == "calibration_points"
abort "Awesome HA view must provide mobile navigation back to Cozinha" unless card_types.include?("/dashboard-casa/cozinha")
abort "Cozinha view must provide mobile navigation to Awesome HA" unless JSON.generate(dashboard).include?("/dashboard-casa/awesome-ha")
camera_path = File.join(root, "custom_components/roborock_live_map/camera.py")
abort "missing Roborock live map camera platform" unless File.file?(camera_path)
abort "Roborock live map camera platform is not forwarded" unless File.read(File.join(root, "custom_components/roborock_live_map/__init__.py")).include?("Platform.CAMERA")

puts "Awesome HA baseline contract: OK"

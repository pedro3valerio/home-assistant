#!/usr/bin/env ruby

require "json"
require "digest"

module AwesomeHADashboardSync
  module_function

  def sync(source_path, runtime_path, resources_path = File.join(File.dirname(runtime_path), "lovelace_resources"))
    source = JSON.parse(File.read(source_path))
    runtime = JSON.parse(File.read(runtime_path))
    config = runtime.fetch("data").fetch("config")
    awesome_view = source.fetch("views").find { |view| view.fetch("title") == "Awesome HA" }
    raise "source dashboard has no Awesome HA view" unless awesome_view

    managed_resources = source.fetch("resources")
    managed_urls = managed_resources.map { |resource| resource.fetch("url") }
    existing_resources = if File.file?(resources_path)
      JSON.parse(File.read(resources_path))
    else
      {
        "version" => 1,
        "minor_version" => 1,
        "key" => "lovelace_resources",
        "data" => { "items" => [] },
      }
    end
    legacy_config_resources = config.delete("resources") || []
    existing_items = (existing_resources.dig("data", "items") || []) + legacy_config_resources
    resources = []
    seen_urls = {}
    used_ids = {}
    existing_items.each_with_index do |item, index|
      url = item["url"]
      next if url && managed_urls.include?(url)
      next if url && seen_urls[url]

      identity = url || JSON.generate(item)
      id = item["id"] || Digest::SHA256.hexdigest(identity)[0, 32]
      suffix = 0
      while used_ids[id]
        suffix += 1
        id = Digest::SHA256.hexdigest("#{identity}:#{index}:#{suffix}")[0, 32]
      end
      resources << item.merge("id" => id)
      used_ids[id] = true
      seen_urls[url] = true if url
    end
    managed_resources.each do |resource|
      existing = existing_items.find { |item| item["url"] == resource.fetch("url") }
      identity = resource.fetch("url")
      id = existing&.fetch("id", nil) || resource["id"] || Digest::SHA256.hexdigest(identity)[0, 32]
      suffix = 0
      while used_ids[id]
        suffix += 1
        id = Digest::SHA256.hexdigest("#{identity}:#{suffix}")[0, 32]
      end
      resources << resource.merge("id" => id)
      used_ids[id] = true
    end
    existing_resources["version"] = 1
    existing_resources["minor_version"] ||= 1
    existing_resources["key"] = "lovelace_resources"
    existing_resources["data"] ||= {}
    existing_resources["data"]["items"] = resources

    config["kiosk_mode"] = deep_merge(config.fetch("kiosk_mode", {}), source.fetch("kiosk_mode"))
    views = config.fetch("views")
    matching_indexes = views.each_index.select { |index| views.fetch(index)["path"] == awesome_view["path"] }
    if matching_indexes.empty?
      views << awesome_view
    else
      first_index = matching_indexes.first
      views.replace(views.each_with_index.reject { |_view, index| matching_indexes.include?(index) && index != first_index }.map(&:first))
      views[first_index] = awesome_view
    end

    sync_cozinha_navigation!(source, views)

    atomic_write(resources_path, existing_resources, File.file?(resources_path) ? File.stat(resources_path).mode & 0o777 : 0o600)
    atomic_write(runtime_path, runtime, File.stat(runtime_path).mode & 0o777)
  end

  def deep_merge(existing, updates)
    existing.merge(updates) do |_key, old_value, new_value|
      old_value.is_a?(Hash) && new_value.is_a?(Hash) ? deep_merge(old_value, new_value) : new_value
    end
  end

  def sync_cozinha_navigation!(source, views)
    source_cozinha = source.fetch("views").find { |view| view["path"] == "cozinha" }
    runtime_cozinha = views.find { |view| view["path"] == "cozinha" }
    return unless source_cozinha && runtime_cozinha

    navigation_card = source_cozinha.fetch("sections", []).flat_map { |section| section.fetch("cards", []) }.find { |card| card["name"] == "Abrir Awesome HA" }
    return unless navigation_card

    section = runtime_cozinha.fetch("sections", []).first
    return unless section

    cards = section.fetch("cards")
    existing_index = cards.index { |card| card["name"] == "Abrir Awesome HA" }
    existing_index ? cards[existing_index] = navigation_card : cards.unshift(navigation_card)
  end

  def atomic_write(path, object, mode)
    temporary_path = "#{path}.tmp.#{$$}"
    File.write(temporary_path, JSON.pretty_generate(object) + "\n")
    File.chmod(mode, temporary_path)
    File.rename(temporary_path, path)
  rescue StandardError
    File.delete(temporary_path) if File.file?(temporary_path)
    raise
  end
end

if $PROGRAM_NAME == __FILE__
  runtime_path = ARGV.fetch(0) { abort "usage: sync_awesome_ha_dashboard.rb RUNTIME_DASHBOARD [SOURCE_DASHBOARD] [RESOURCES_STORAGE]" }
  source_path = ARGV.fetch(1, File.expand_path("../dashboards/casa.json", __dir__))
  resources_path = ARGV.fetch(2, File.join(File.dirname(runtime_path), "lovelace_resources"))
  AwesomeHADashboardSync.sync(source_path, runtime_path, resources_path)
  puts "Awesome HA dashboard synchronized: #{runtime_path}"
  puts "Awesome HA resources synchronized: #{resources_path}"
end

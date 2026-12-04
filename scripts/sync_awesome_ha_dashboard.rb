#!/usr/bin/env ruby

require "json"

module AwesomeHADashboardSync
  module_function

  def sync(source_path, runtime_path)
    source = JSON.parse(File.read(source_path))
    runtime = JSON.parse(File.read(runtime_path))
    config = runtime.fetch("data").fetch("config")
    awesome_view = source.fetch("views").find { |view| view.fetch("title") == "Awesome HA" }
    raise "source dashboard has no Awesome HA view" unless awesome_view

    config["resources"] = source.fetch("resources")
    config["kiosk_mode"] = source.fetch("kiosk_mode")
    views = config.fetch("views")
    existing_index = views.index { |view| view.fetch("title") == "Awesome HA" }
    existing_index ? views[existing_index] = awesome_view : views << awesome_view

    temporary_path = "#{runtime_path}.tmp.#{$$}"
    File.write(temporary_path, JSON.pretty_generate(runtime) + "\n")
    File.chmod(File.stat(runtime_path).mode & 0o777, temporary_path)
    File.rename(temporary_path, runtime_path)
  rescue StandardError
    File.delete(temporary_path) if temporary_path && File.file?(temporary_path)
    raise
  end
end

if $PROGRAM_NAME == __FILE__
  runtime_path = ARGV.fetch(0) { abort "usage: sync_awesome_ha_dashboard.rb RUNTIME_DASHBOARD [SOURCE_DASHBOARD]" }
  source_path = ARGV.fetch(1, File.expand_path("../dashboards/casa.json", __dir__))
  AwesomeHADashboardSync.sync(source_path, runtime_path)
  puts "Awesome HA dashboard synchronized: #{runtime_path}"
end

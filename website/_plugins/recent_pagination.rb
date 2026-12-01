# jekyll-paginate counts every post; the home list excludes the seven-part series.
# Drop only generated overflow pages before sitemap rendering, keeping all posts.
Jekyll::Hooks.register :site, :pre_render do |site|
  page_size = site.config.fetch('paginate', 8).to_i
  next if page_size <= 0

  recent_count = site.posts.docs.count { |post| post.data['series_order'].nil? }
  last_page = [(recent_count.to_f / page_size).ceil, 1].max
  site.pages.reject! do |page|
    page.respond_to?(:pager) && page.pager && page.pager.page > last_page
  end
end

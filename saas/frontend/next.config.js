/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  images: {
    domains: ['flowai-uploads.s3.amazonaws.com'],
  },
}

module.exports = nextConfig

import { motion } from 'framer-motion'
import { Card, CardContent, CardHeader } from '@/components/ui/card'
import { Star, Quote } from 'lucide-react'

export function ReviewsSection() {
  const testimonials = [
    {
      name: "Dr. Rajesh Kumar",
      role: "Municipal Commissioner",
      location: "Smart City Initiative, Bangalore",
      avatar: "https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=150&h=150&fit=crop&crop=face",
      rating: 5,
      feedback: "CivicLens has transformed our city's response time from weeks to hours. The AI prioritization ensures critical issues like water leaks and traffic signals get immediate attention. The blockchain transparency has eliminated corruption complaints entirely.",
      highlight: "Response time reduced by 85%"
    },
    {
      name: "Priya Sharma",
      role: "Senior City Engineer",
      location: "Public Works Department, Pune",
      avatar: "https://images.unsplash.com/photo-1494790108755-2616b612b47c?w=150&h=150&fit=crop&crop=face",
      rating: 5,
      feedback: "The predictive analytics feature is incredible. We can now identify infrastructure issues before they become major problems. The cost estimation AI helps us budget accurately and the multilingual support ensures every citizen can participate.",
      highlight: "40% reduction in emergency repairs"
    },
    {
      name: "Arjun Patel",
      role: "Active Citizen User",
      location: "Resident, Ahmedabad",
      avatar: "https://images.unsplash.com/photo-1472099645785-5658abf4ff4e?w=150&h=150&fit=crop&crop=face",
      rating: 5,
      feedback: "Finally, a platform where my voice matters! I reported a dangerous pothole near my kids' school and it was fixed within 6 hours. The real-time updates and photo verification gave me complete confidence in the process.",
      highlight: "Issues resolved in under 24 hours"
    }
  ]

  const containerVariants = {
    hidden: { opacity: 0 },
    visible: {
      opacity: 1,
      transition: {
        staggerChildren: 0.3
      }
    }
  }

  const cardVariants = {
    hidden: { opacity: 0, y: 50 },
    visible: { 
      opacity: 1, 
      y: 0,
      transition: {
        duration: 0.8,
        ease: "easeOut"
      }
    }
  }

  return (
    <section id="reviews" className="py-24 bg-gradient-to-br from-blue-50 via-white to-purple-50 dark:from-gray-900 dark:via-gray-900 dark:to-blue-900/20">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        
        {/* Section Header */}
        <motion.div
          className="text-center mb-16"
          initial={{ opacity: 0, y: 30 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.8 }}
        >
          <h2 className="text-4xl md:text-5xl font-bold mb-6">
            <span className="text-foreground">What Our</span>
            <br />
            <span className="bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent">
              Partners Say
            </span>
          </h2>
          <p className="text-xl text-muted-foreground max-w-3xl mx-auto leading-relaxed">
            Hear from municipal leaders, engineers, and citizens who are transforming their communities with CivicLens
          </p>
        </motion.div>

        {/* Testimonials Grid */}
        <motion.div
          className="grid grid-cols-1 lg:grid-cols-3 gap-8"
          variants={containerVariants}
          initial="hidden"
          whileInView="visible"
          viewport={{ once: true, margin: "-100px" }}
        >
          {testimonials.map((testimonial, index) => (
            <motion.div
              key={testimonial.name}
              variants={cardVariants}
              whileHover={{ 
                scale: 1.03,
                boxShadow: "0 25px 50px -12px rgba(0, 0, 0, 0.25)"
              }}
              className="group"
            >
              <Card className="h-full border-0 shadow-lg hover:shadow-xl transition-all duration-500 glass relative overflow-hidden">
                {/* Quote Icon */}
                <motion.div
                  className="absolute top-6 right-6 opacity-20 group-hover:opacity-30 transition-opacity duration-300"
                  whileHover={{ rotate: 5, scale: 1.1 }}
                >
                  <Quote className="w-8 h-8 text-blue-600" />
                </motion.div>

                <CardHeader className="pb-4">
                  {/* User Info */}
                  <div className="flex items-center space-x-4 mb-6">
                    <motion.div
                      className="relative"
                      whileHover={{ scale: 1.1 }}
                      transition={{ type: "spring", stiffness: 300 }}
                    >
                      <img
                        src={testimonial.avatar}
                        alt={testimonial.name}
                        className="w-16 h-16 rounded-full object-cover border-4 border-white dark:border-gray-800 shadow-lg"
                      />
                      <div className="absolute -bottom-1 -right-1 w-6 h-6 bg-green-500 rounded-full border-2 border-white dark:border-gray-800"></div>
                    </motion.div>
                    
                    <div className="flex-1">
                      <h4 className="font-bold text-lg group-hover:text-blue-600 transition-colors duration-300">
                        {testimonial.name}
                      </h4>
                      <p className="text-sm font-medium text-blue-600">
                        {testimonial.role}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        {testimonial.location}
                      </p>
                    </div>
                  </div>

                  {/* Rating */}
                  <div className="flex items-center space-x-1 mb-4">
                    {Array.from({ length: testimonial.rating }).map((_, i) => (
                      <motion.div
                        key={i}
                        initial={{ opacity: 0, scale: 0 }}
                        whileInView={{ opacity: 1, scale: 1 }}
                        viewport={{ once: true }}
                        transition={{ delay: index * 0.3 + i * 0.1 }}
                      >
                        <Star className="w-5 h-5 fill-yellow-400 text-yellow-400" />
                      </motion.div>
                    ))}
                  </div>
                </CardHeader>

                <CardContent className="pt-0">
                  {/* Testimonial Text */}
                  <motion.blockquote
                    className="text-muted-foreground leading-relaxed mb-6 italic"
                    initial={{ opacity: 0 }}
                    whileInView={{ opacity: 1 }}
                    viewport={{ once: true }}
                    transition={{ delay: index * 0.3 + 0.5 }}
                  >
                    "{testimonial.feedback}"
                  </motion.blockquote>

                  {/* Highlight Badge */}
                  <motion.div
                    className="inline-block px-4 py-2 bg-gradient-to-r from-blue-500 to-purple-500 text-white text-sm font-medium rounded-full"
                    initial={{ opacity: 0, y: 20 }}
                    whileInView={{ opacity: 1, y: 0 }}
                    viewport={{ once: true }}
                    transition={{ delay: index * 0.3 + 0.7 }}
                    whileHover={{ scale: 1.05 }}
                  >
                    {testimonial.highlight}
                  </motion.div>
                </CardContent>

                {/* Hover Effect Gradient */}
                <motion.div
                  className="absolute inset-0 bg-gradient-to-br from-blue-500/5 to-purple-500/5 opacity-0 group-hover:opacity-100 transition-opacity duration-500 pointer-events-none"
                />
              </Card>
            </motion.div>
          ))}
        </motion.div>

        {/* Bottom Stats Row */}
        <motion.div
          className="grid grid-cols-2 md:grid-cols-4 gap-8 mt-20 pt-12 border-t border-border"
          initial={{ opacity: 0, y: 30 }}
          whileInView={{ opacity: 1, y: 0 }}
          viewport={{ once: true }}
          transition={{ duration: 0.8, delay: 0.5 }}
        >
          {[
            { value: "500+", label: "Cities Onboarded" },
            { value: "50k+", label: "Issues Resolved" },
            { value: "4.9/5", label: "User Rating" },
            { value: "99.8%", label: "Uptime Guarantee" }
          ].map((stat, index) => (
            <motion.div
              key={stat.label}
              className="text-center group cursor-pointer"
              whileHover={{ scale: 1.05 }}
              initial={{ opacity: 0, y: 20 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: index * 0.1 + 0.8 }}
            >
              <motion.div
                className="text-3xl md:text-4xl font-bold bg-gradient-to-r from-blue-600 to-purple-600 bg-clip-text text-transparent mb-2 group-hover:scale-110 transition-transform duration-300"
                whileHover={{ 
                  backgroundImage: "linear-gradient(to right, #3b82f6, #8b5cf6, #f59e0b)" 
                }}
              >
                {stat.value}
              </motion.div>
              <div className="text-sm text-muted-foreground font-medium">
                {stat.label}
              </div>
            </motion.div>
          ))}
        </motion.div>
      </div>
    </section>
  )
}

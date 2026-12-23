package com.atstudio.atstudio.service;

import org.springframework.boot.jdbc.test.autoconfigure.AutoConfigureTestDatabase;
import org.springframework.boot.test.context.TestConfiguration;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Import;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.jdbc.datasource.DriverManagerDataSource;
import org.springframework.test.context.TestPropertySource;

import javax.sql.DataSource;
import java.nio.file.Path;
import java.util.Objects;

/**
 * Compiled only by sales_order_mysql.py. Reuse the entire candidate order suite,
 * substituting an isolated, preloaded InnoDB schema for Hibernate's H2 fixture.
 */
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
@TestPropertySource(properties = {"spring.jpa.hibernate.ddl-auto=none", "spring.sql.init.mode=never"})
@Import(SalesOrderMySqlIntegrationTest.MySqlFixture.class)
class SalesOrderMySqlIntegrationTest extends SalesOrderEvidenceIntegrationTest {
    @TestConfiguration
    static class MySqlFixture {
        @Bean
        DataSource isolatedSalesDatabase() throws Exception {
            String schema = Objects.requireNonNull(System.getenv("ATS_SALES_DATABASE"));
            int port = Integer.parseInt(System.getenv("ATS_SALES_PORT"));
            if (!schema.matches("ats_sales_[0-9a-f]{24}") || port < 1024 || port > 65535) {
                throw new IllegalStateException("Invalid synthetic sales database");
            }
            Path data = Path.of(System.getenv("ATS_SALES_FIXTURE")).toRealPath().resolve("fixture/data");
            var source = new DriverManagerDataSource("jdbc:mysql://127.0.0.1:" + port + "/" + schema,
                    "sales_fixture", Objects.requireNonNull(System.getenv("ATS_SALES_PASSWORD")));
            var db = new JdbcTemplate(source);
            var location = Path.of(db.queryForObject("SELECT @@datadir", String.class)).toRealPath();
            if (!data.equals(location) || !schema.equals(db.queryForObject("SELECT DATABASE()", String.class))) {
                throw new IllegalStateException("Unexpected synthetic sales database identity");
            }
            return source;
        }
    }

    @Override
    void resetSalesSchema(JdbcTemplate fixture) {
        for (var table : SALES_TABLES) fixture.update("DELETE FROM " + table);
    }
}

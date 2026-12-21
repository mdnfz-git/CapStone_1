-- MySQL dump 10.13  Distrib 8.0.46, for Win64 (x86_64)
--
-- Host: localhost    Database: shipping
-- ------------------------------------------------------
-- Server version	8.0.46

/*!40101 SET @OLD_CHARACTER_SET_CLIENT=@@CHARACTER_SET_CLIENT */;
/*!40101 SET @OLD_CHARACTER_SET_RESULTS=@@CHARACTER_SET_RESULTS */;
/*!40101 SET @OLD_COLLATION_CONNECTION=@@COLLATION_CONNECTION */;
/*!50503 SET NAMES utf8mb4 */;
/*!40103 SET @OLD_TIME_ZONE=@@TIME_ZONE */;
/*!40103 SET TIME_ZONE='+00:00' */;
/*!40014 SET @OLD_UNIQUE_CHECKS=@@UNIQUE_CHECKS, UNIQUE_CHECKS=0 */;
/*!40014 SET @OLD_FOREIGN_KEY_CHECKS=@@FOREIGN_KEY_CHECKS, FOREIGN_KEY_CHECKS=0 */;
/*!40101 SET @OLD_SQL_MODE=@@SQL_MODE, SQL_MODE='NO_AUTO_VALUE_ON_ZERO' */;
/*!40111 SET @OLD_SQL_NOTES=@@SQL_NOTES, SQL_NOTES=0 */;

--
-- Table structure for table `raw_data`
--

DROP TABLE IF EXISTS `raw_data`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `raw_data` (
  `Type` text,
  `Days_for_shipping_real` bigint DEFAULT NULL,
  `Days_for_shipment_scheduled` bigint DEFAULT NULL,
  `Benefit_per_order` double DEFAULT NULL,
  `Sales_per_customer` double DEFAULT NULL,
  `Delivery_Status` text,
  `Late_delivery_risk` bigint DEFAULT NULL,
  `Category_Id` bigint DEFAULT NULL,
  `Category_Name` text,
  `Customer_City` text,
  `Customer_Country` text,
  `Customer_Id` bigint DEFAULT NULL,
  `Customer_Segment` text,
  `Customer_State` text,
  `Customer_Zipcode` double DEFAULT NULL,
  `Department_Id` bigint DEFAULT NULL,
  `Department_Name` text,
  `Latitude` double DEFAULT NULL,
  `Longitude` double DEFAULT NULL,
  `Market` text,
  `Order_City` text,
  `Order_Country` text,
  `Order_Customer_Id` bigint DEFAULT NULL,
  `order_date_DateOrders` datetime DEFAULT NULL,
  `Order_Id` bigint DEFAULT NULL,
  `Order_Item_Cardprod_Id` bigint DEFAULT NULL,
  `Order_Item_Discount` double DEFAULT NULL,
  `Order_Item_Discount_Rate` double DEFAULT NULL,
  `Order_Item_Id` bigint DEFAULT NULL,
  `Order_Item_Product_Price` double DEFAULT NULL,
  `Order_Item_Profit_Ratio` double DEFAULT NULL,
  `Order_Item_Quantity` bigint DEFAULT NULL,
  `Sales` double DEFAULT NULL,
  `Order_Item_Total` double DEFAULT NULL,
  `Order_Profit_Per_Order` double DEFAULT NULL,
  `Order_Region` text,
  `Order_State` text,
  `Order_Status` text,
  `Order_Zipcode` double DEFAULT NULL,
  `Product_Card_Id` bigint DEFAULT NULL,
  `Product_Category_Id` bigint DEFAULT NULL,
  `Product_Name` text,
  `Product_Price` double DEFAULT NULL,
  `Product_Status` bigint DEFAULT NULL,
  `shipping_date_DateOrders` datetime DEFAULT NULL,
  `Shipping_Mode` text
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;

--
-- Table structure for table `shipping_mode_predictions`
--

DROP TABLE IF EXISTS `shipping_mode_predictions`;
/*!40101 SET @saved_cs_client     = @@character_set_client */;
/*!50503 SET character_set_client = utf8mb4 */;
CREATE TABLE `shipping_mode_predictions` (
  `Order_Item_Id` bigint DEFAULT NULL,
  `Order_Id` bigint DEFAULT NULL,
  `Actual_Shipping_Mode` text,
  `Predicted_Shipping_Mode` text,
  `Prediction_Confidence` double DEFAULT NULL,
  `Previous_Order_Mode` text,
  `Prediction_Match` bigint DEFAULT NULL,
  `Selected_Model` text
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
/*!40101 SET character_set_client = @saved_cs_client */;
/*!40103 SET TIME_ZONE=@OLD_TIME_ZONE */;

/*!40101 SET SQL_MODE=@OLD_SQL_MODE */;
/*!40014 SET FOREIGN_KEY_CHECKS=@OLD_FOREIGN_KEY_CHECKS */;
/*!40014 SET UNIQUE_CHECKS=@OLD_UNIQUE_CHECKS */;
/*!40101 SET CHARACTER_SET_CLIENT=@OLD_CHARACTER_SET_CLIENT */;
/*!40101 SET CHARACTER_SET_RESULTS=@OLD_CHARACTER_SET_RESULTS */;
/*!40101 SET COLLATION_CONNECTION=@OLD_COLLATION_CONNECTION */;
/*!40111 SET SQL_NOTES=@OLD_SQL_NOTES */;

-- Dump completed on 2026-12-21 10:28:17
